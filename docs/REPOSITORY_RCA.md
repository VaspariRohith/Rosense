# Repository contributors, privacy and CI RCA

## Why GitHub Actions appeared as a contributor

The previous bidirectional synchronization workflow explicitly configured its
commit author and committer as `github-actions[bot]`, then performed an unrestricted
`git merge --allow-unrelated-histories`. When the independently published Windows
and Mac histories diverged, two merge commits were authored under that identity.
GitHub's contributors list derives from commit authors, so it included the bot.
This was our synchronization configuration, not evidence of an unknown person
gaining repository access. GitHub Actions is the automation service, not ChatGPT.

Both merges were inspected: each had a parent with exactly the same source tree.
Their redundant merge nodes can be removed without losing source content. The
cleanup preserves source-bearing commits, normalizes maintainer identities to
the public GitHub handle/no-reply address, and changes synchronization to
`git merge --ff-only`. It now stops on divergent histories instead of creating a
merge commit. The bot can run CI or push an existing commit without becoming its
author. Contributor listings are cached by GitHub and may refresh later.
[GitHub documents contributor identification and caching here](https://docs.github.com/en/rest/repos/repos#list-repository-contributors).

## Personal information found

Some historical author/committer metadata contained the maintainer's personal
name and personal email. Recent commits also used a profile display name instead
of the requested GitHub handle. Those identities are replaced in reachable
history. The tracked-file and historical-blob scan found no credentials or
personal user-folder paths; ignored local preferences/runtimes are not published.
A private pre-cleanup recovery copy remains outside both repositories.

This cleanup covers reachable repository history, not other people's downloaded
copies or GitHub's retained/cached records. Those are outside a Git push's control.
The public report deliberately does not repeat the removed personal information.

## Why the failure notifications arrived

The notifications refer to intermediate checks while the clean-install audit was
being fixed. GitHub sends failure notifications for each failed run; a later pass
does not retract an earlier email. The screenshot matches Windows-repo runs 16/18
and Mac-repo runs 15/17.

| Failure | Root cause | Correction |
| --- | --- | --- |
| First Mac bootstrap | Setup searched all Apple-platform SDL frameworks and expected exactly one. | Select the universal `macos-arm64_x86_64` desktop framework and verify its binary/version. |
| Long Mac test run, cancelled for diagnosis | A fixture wrote an oversized message to a blocking socketpair before running the reader; macOS has a smaller buffer. | Interleave bounded test writes/reads, add writer timeout and a ten-minute CI job limit. The production transport was already nonblocking. |
| Subsequent Mac test failures | Four command-lifecycle fixtures sent Windows Ctrl+Win on Mac, whose parser correctly rejects Win. | Use each platform's real default shortcut and verify ownership/reverse release. |

The corrected runs subsequently passed Windows and macOS jobs in both repositories.
The source-folder cleanup is checked again with the complete regression suite,
helper-launch integration checks, fresh bootstrap and both native CI platforms.
Passing CI is not a claim of broad MacBook/controller testing: Mac remains early
beta and Surfshark automatic connection remains known unreliable.

## Retained Actions metadata

Eight historical Actions runs per repository still exposed old commit identity
metadata after the branch rewrite. Their logs were backed up privately and those
run records removed as part of the privacy cleanup. The earlier notifications
may therefore point at removed historical runs. Fresh checks on cleaned commits
provide the current test evidence. This does not recall email already delivered
or purge GitHub's unreachable commit cache.
