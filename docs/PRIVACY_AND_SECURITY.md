# Privacy and repository security

Public source uses the maintainer's GitHub handle and RoSense project name.
Maintainer commits use GitHub's no-reply email. Personal contact details,
absolute personal paths, local preferences, credentials, downloaded runtimes,
artwork caches, logs and recovery archives do not belong in the repository.

## Local application data

Dictation profiles, app/file/location aliases, appearance choices, interpreter
markers and diagnostic logs stay in the installation folder. They are ignored
by Git. Aliases may contain private file paths: do not upload those settings.
RoSense does not log command transcripts. Its private command panel passes
text locally over bounded authenticated loopback messages; the configured
external dictation provider has its own microphone/cloud/privacy behavior.

## Publication checks

`python tools/check_publication.py --history` checks tracked files and reachable
history for credential patterns, private email/path patterns, private local files,
non-no-reply commit identities and automation-authored commits. It prints finding
categories, never matching secret/contact values. CI runs this check on both OSes.
This is an automated safeguard, not proof that every possible kind of personal
data has been identified. Review screenshots, logs and changes before sharing.

Synchronization only fast-forwards existing commits after checks pass. It does
not create commits or change authors. Divergence requires maintainer review.
Do not add secrets to workflows; pull-request tests have read-only permissions.
Repository settings enable GitHub secret scanning/push protection where available.

## History cleanup and existing clones

The repository history was rewritten to remove personal author metadata and two
content-redundant automation merges. Existing checkouts should be cloned afresh
into a new folder. Preserve ignored settings locally first, then rerun setup.
Do not merge an old checkout into the cleaned history: it can reintroduce removed
commits. No historical recovery bundle is published.

Rewriting the default branch cannot erase copies already downloaded, third-party
forks, historical Actions records or GitHub's cached/unreachable commit views.
GitHub also caches contributor results; the visible list can lag cleaned history.
See [GitHub's history-removal guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
For actual credential exposure, revoke it with the issuer; never post it in an issue.

For ordinary bugs or non-sensitive security questions, use the repository issues.
Do not publish credentials, personal dictation or unredacted logs in a report.
