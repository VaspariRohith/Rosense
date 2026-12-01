"""Optional Sony product imagery, cached locally and never redistributed in Git.

The selected finish is a visual preference, not a detected hardware property.
"""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.artwork'
PREFERENCE = ROOT / '.appearance.json'
FINISHES = {entry['name']: entry for entry in
            json.loads((ROOT / 'controller_catalog.json').read_text(encoding='utf-8'))}
MODELS = {'dualsense': 'DualSense', 'edge': 'DualSense Edge'}


def finishes_for(model):
    return [name for name, entry in FINISHES.items() if entry['model'] == model]


def preferences():
    try:
        saved = json.loads(PREFERENCE.read_text(encoding='utf-8'))
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError):
        return {}


def selected_finish(model='dualsense'):
    saved = preferences()
    by_model = saved.get('finishes', {})
    finish = by_model.get(model) if isinstance(by_model, dict) else None
    # Migrate the original three-finish preference without losing the user's choice.
    if finish is None and model == 'dualsense':
        finish = saved.get('finish')
    if isinstance(finish, str) and finish in finishes_for(model):
        return finish
    return 'Edge · Classic White' if model == 'edge' else 'Chroma Pearl'


def save_finish(finish):
    if finish not in FINISHES:
        raise ValueError('Unknown controller finish')
    saved = preferences()
    previous = saved.get('finishes', {})
    by_model = dict(previous) if isinstance(previous, dict) else {}
    legacy = saved.get('finish')
    if isinstance(legacy, str) and legacy in finishes_for('dualsense'):
        by_model.setdefault('dualsense', legacy)
    by_model[FINISHES[finish]['model']] = finish
    temporary = PREFERENCE.with_suffix('.tmp')
    temporary.write_text(json.dumps({'finishes': by_model}, indent=2), encoding='utf-8')
    temporary.replace(PREFERENCE)


def artwork_path(finish):
    return CACHE / (FINISHES[finish]['asset'] + '.png')


def load_photo(finish):
    """No network access during GUI startup, input polling or finish selection."""
    try:
        from PIL import Image
        with Image.open(artwork_path(finish)) as source:
            image = source.convert('RGBA')
            # Remove transparent staging margins, retaining the complete controller.
            return image.crop(image.getbbox())
    except (ImportError, OSError, ValueError):
        return None


def download_artwork(workers=4):
    """Fetch independently so a retired asset cannot block the rest of the gallery."""
    CACHE.mkdir(exist_ok=True)

    def download(finish):
        entry = FINISHES[finish]
        digest = entry['sha256']
        destination = artwork_path(finish)
        if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
            return
        with urlopen(entry['url'], timeout=20) as response:
            data = response.read(3_000_001)
        if len(data) > 3_000_000 or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'{finish} reference image changed; using the built-in illustration.')
        temporary = destination.with_suffix('.tmp')
        temporary.write_bytes(data)
        temporary.replace(destination)

    def attempt(finish):
        try:
            download(finish)
        except (OSError, ValueError) as error:
            return f'{finish}: {error}'
        return None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [error for error in pool.map(attempt, FINISHES) if error]


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(errors='replace')
    try:
        errors = download_artwork()
        for error in errors:
            print(f'Optional artwork unavailable: {error}')
        print(f'Controller reference images available: {len(FINISHES)-len(errors)}/{len(FINISHES)}.')
        print('Copyright Sony Interactive Entertainment. Source credits are in ARTWORK.md.')
    except (OSError, ValueError) as error:
        print(f'Optional artwork unavailable: {error}')
        print('The built-in controller illustration remains available offline.')
