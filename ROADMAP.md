# Roadmap

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

What comes next. What is done is in [CHANGELOG.md](CHANGELOG.md).

## Now: run 10, the deploy to a Business VM

- The last run of the v1.0.0 cycle ([run plan, "Run 10"](docs/design/2026-12-08-tecbase-base-run-plan.md)). The owner adjusts its brief when it starts.
- It builds the deploy commands that the [operator runbooks](docs/operations/) describe as "planned: run 10", and tests them on a test VM.
- The owner added HTTPS (a domain name and an automatic certificate) to it on 2026-12-18: no real customer runs on plain HTTP.
- Open question for the owner: which version run 10's release builds, because the tag `v1.0.0` is already on the code before run 10.

| Blocker | Whose |
|---|---|
| A test Ubuntu LTS VM, reached through the electerm MCP | the owner |
| A read-only GitHub token for the image and the setup script | the owner |

## Next: the v1.0.1 cycle

- The till extras, the lock-date screen and run 9b (the MyInvois proof): the [v1.0.1 backlog](docs/design/v1.0.1-backlog.md).
- Run 9b needs the owner's MyInvois pre-production account, with Odoo added as intermediary.

## Later

- A copy of the backups outside the VM (an accepted risk in v1).
- Uptime alerts.
