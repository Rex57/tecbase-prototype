# Roadmap

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

What comes next. What is done is in [CHANGELOG.md](CHANGELOG.md).

## Now: the first real server

- Run 10 built the setup, the `tecbase` command and the release ([run plan, "Run 10"](docs/design/2026-12-08-tecbase-base-run-plan.md)). GitHub tests them on Ubuntu 24.04 and 26.04 in each test run.
- Image 1.0.0 is in the private registry since 2026-12-19. The repo has the **Write** role on the package (seen by the owner on 2026-12-22): step 7 of [The first release](docs/operations/release-a-version.md#the-first-release). No release from GitHub has used it yet.
- The first real server does the [go-live check list](docs/operations/set-up-a-business.md#go-live-check-list): a real domain and its certificate, the image from the registry, a reboot and a power cut, a large backup, and email.

| Blocker | Whose |
|---|---|
| A real Ubuntu server with a domain name | the owner |
| The registry token of that server | the owner |

## Next: the v1.0.1 cycle

- The Kitchen Display and the fix of `tecbase backup` are built: see [CHANGELOG.md](CHANGELOG.md).
- Next: the tag `v1.0.1` and its release, after the owner's word ([Release a version](docs/operations/release-a-version.md)). Then `tecbase update` on each server.
- It is the first release that GitHub makes with the **Write** role. When it fails, `deploy/release.sh 1.0.1` makes the release from the Mac.

## Then: the v1.0.2 cycle

- The till extras, the lock-date screen, the server items and run 9b (the MyInvois proof): the [v1.0.2 backlog](docs/design/v1.0.2-backlog.md).
- Run 9b needs the owner's MyInvois pre-production account, with Odoo added as intermediary.

## Later

- A copy of the backups outside the VM (an accepted risk in v1).
- Uptime alerts.
