"""Check tracked source and optional reachable history before public publication.

This is a conservative automated check, not a guarantee against all private data.
It never prints matched credentials, emails or absolute user paths.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(rb'(?:gh[pousr]_[A-Za-z0-9_]{24,}|github_pat_[A-Za-z0-9_]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|sk-[A-Za-z0-9]{30,})')
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+[.][A-Za-z]{2,})')
USER_PATH = re.compile(rb"(?i)[A-Z]:[\\/]+Users[\\/]+([^\\/\s\"'<>]+)")
EXAMPLE_USERS = {b'user', b'username', b'example', b'public', b'default', b'runner', b'runneradmin'}
SAFE_EMAIL_DOMAINS = {b'users.noreply.github.com', b'noreply.github.com', b'example.com', b'example.invalid'}
LOCAL_NAMES = {'.env', '.python-path', '.python-path.macos', '.appearance.json', '.instance.lock', 'id_rsa', 'id_ed25519'}
LOCAL_DIRS = {'.runtime', '.venv', '.artwork', '__pycache__', '.ssh', '.aws'}


def inspect_text(data):
    reasons = set()
    if b'\x00' in data:
        return reasons
    if SECRET.search(data):
        reasons.add('credential or private key pattern')
    if any(m.group(1).lower() not in SAFE_EMAIL_DOMAINS for m in EMAIL.finditer(data)):
        reasons.add('email outside public no-reply/example domains')
    if any(m.group(1).lower().strip(b'<>') not in EXAMPLE_USERS for m in USER_PATH.finditer(data)):
        reasons.add('absolute personal user path')
    return reasons


def inspect_path(name):
    path = Path(name)
    base = path.name.lower()
    return (any(part.lower() in LOCAL_DIRS for part in path.parts) or
            base in LOCAL_NAMES or base.startswith('.env.') or
            (base.startswith(('local_settings', 'dictation_settings', 'command_settings')) and base.endswith(('.json', '.tmp'))) or
            path.suffix.lower() in {'.log', '.pem', '.key', '.p12', '.pfx', '.bundle', '.sqlite', '.sqlite3'})


def inspect_identity(name, email):
    reasons = set()
    if '[bot]' in name.lower():
        reasons.add('automation must not author commits')
    if not email.endswith('@users.noreply.github.com'):
        reasons.add('commit identity must use GitHub no-reply email')
    else:
        handle = email.split('@')[0].split('+')[-1]
        if name.casefold() != handle.casefold():
            reasons.add('commit name must use its public GitHub handle')
    return reasons


def check(git='git', history=False):
    def run(*args):
        return subprocess.check_output([git, '-C', str(ROOT), *args], stderr=subprocess.PIPE)
    problems = []
    files = [name.decode('utf-8') for name in run('ls-files', '-z').split(b'\0') if name]
    for name in files:
        if inspect_path(name):
            problems.append(name + ': local/private file must not be tracked')
        path = ROOT / name
        if path.is_file():
            problems.extend(name + ': ' + reason for reason in sorted(inspect_text(path.read_bytes())))
    if history:
        entries = run('log', '--all', '--format=%H%x00%an%x00%ae%x00%cn%x00%ce').decode('utf-8').splitlines()
        for entry in entries:
            sha, author, email, committer, committer_email = entry.split('\0')
            reasons = inspect_identity(author, email) | inspect_identity(committer, committer_email)
            problems.extend(sha[:12]+': '+reason for reason in sorted(reasons))
        # Inspect each historical blob once, without printing its contents.
        objects = [line.split(b' ', 1)[0] for line in run('rev-list', '--objects', '--all').splitlines()]
        if objects:
            batch = subprocess.run([git, '-C', str(ROOT), 'cat-file', '--batch'], input=b'\n'.join(objects)+b'\n', capture_output=True, check=True).stdout
            position = 0
            for oid in objects:
                end = batch.index(b'\n', position)
                header = batch[position:end].split()
                size = int(header[2]); data = batch[end+1:end+1+size]; position = end+2+size
                if header[1] == b'blob':
                    problems.extend(oid.decode()[:12]+': historical '+reason for reason in sorted(inspect_text(data)))
    return files, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', action='store_true', help='Also check identities and all reachable historical blobs')
    parser.add_argument('--git', default='git', help='Git executable')
    args = parser.parse_args()
    files, problems = check(args.git, args.history)
    if problems:
        print('\n'.join(problems))
        raise SystemExit(1)
    print(f'Publication checks passed for {len(files)} tracked files' + (' and reachable history.' if args.history else '.'))


if __name__ == '__main__':
    main()
