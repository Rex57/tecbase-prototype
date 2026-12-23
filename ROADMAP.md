# Roadmap

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

What comes next. What is done is in [CHANGELOG.md](CHANGELOG.md).

## Now: the first real server

- Run 10 built the setup, the `tecbase` command and the release ([run plan, "Run 10"](docs/design/2026-12-08-tecbase-base-run-plan.md)). GitHub tests them on Ubuntu 24.04 and 26.04 in each test run.
- Images 1.0.0 (2026-12-19) and 1.0.1 (2026-12-23) are in the private registry. GitHub made 1.0.1 from the tag `v1.0.1`: see [Release a version](docs/operations/release-a-version.md).
- Version 1.0.1 is out, with the Kitchen Display: see [CHANGELOG.md](CHANGELOG.md). `sudo tecbase update` brings it to each server: [Update a Business](docs/operations/update-a-business.md).
- The first real server does the [go-live check list](docs/operations/set-up-a-business.md#go-live-check-list): a real domain and its certificate, the image from the registry, a reboot and a power cut, a large backup, and email.

| Blocker | Whose |
|---|---|
| A real Ubuntu server with a domain name | the owner |
| The registry token of that server | the owner |

## Next: the v1.0.2 cycle

- The till extras, the lock-date screen, the server items and run 9b (the MyInvois proof): the [v1.0.2 backlog](docs/design/v1.0.2-backlog.md).
- Run 9b needs the owner's MyInvois pre-production account, with Odoo added as intermediary.

## Later

- A copy of the backups outside the VM (an accepted risk in v1).
- Uptime alerts.
