# Deploys

Every deploy, newest first. The `deploy` run's summary on the Actions tab prints the digest lines to copy here.
Staging and production should show the same `sha256:` digest for a release: that is your proof they ran the same box.

| Date | Commit | Staging ran | Production ran | Notes |
|---|---|---|---|---|
| YYYY-MM-DD | 1a2b3c4 | ghcr.io/you/friday@sha256:... | ghcr.io/you/friday@sha256:... | what changed, and the feedback behind it |

## The rollback rehearsal

- What I shipped on purpose, and how it was broken:
- When I noticed (time), and how:
- The workflow run (rollback, with the digest and commit I went back to):
- How many minutes from noticing to production being healthy again:
- The fix I shipped afterwards:
