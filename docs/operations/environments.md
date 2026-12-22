# Environments

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

Commit: e01972646adeacf01809946bb6b03097b97fda56

This page says what runs where, and who uses each place. It is for the Host's operator and the developers.

## Overview

Each row sums up a section below. The sections give the evidence for each claim.

| Place | What runs there | Who uses it | Data of a Business |
|---|---|---|---|
| The Mac | The development containers, the tests | The Host's developers | None: development and demo databases only |
| GitHub Actions | The tests of a commit, the life of a server, the release | The Host's developers, the owner of TecBase | None: test databases only |
| The registry (`ghcr.io/rex57/tecbase`) | The private TecBase image of each version | Each server, with a token that can only read | None |
| The server of a Business | TecBase, PostgreSQL 17, Caddy, the backups | The Host's operator, the Business's users, its Customers on the portal | The Business's own data |

```mermaid
flowchart LR
  M[The Mac: development] -->|push to a ci/ branch| G[GitHub Actions: tests]
  M -->|push of a version tag| L[GitHub Actions: release]
  L --> R[(The private registry)]
  R -->|tecbase setup, tecbase update| B[The server of each Business]
```

Figure: a version goes from a tag to the registry. Each server takes it from there when the operator runs a command. Nothing updates a server by itself.

## The image

- The same Dockerfile makes the image of the Mac and of every server. It is Odoo 20 Community of a fixed date, with the TecBase and OCA modules (confirmed: Dockerfile:1-3).
- The shipped image is the default stage. It copies `addons/`, `oca/` and the `tecbase` command, and has no browser (confirmed: Dockerfile:30-38) (confirmed: dev/test.sh:192).
- The `dev-test` stage adds Chromium for Odoo's browser tests. Only the Mac and GitHub Actions use it (confirmed: Dockerfile:16-28).
- The image's version is its tag. An image built with no version shows "TecBase dev" (confirmed: Dockerfile:4-6) (confirmed: addons/tecbase_theme/models/ir_http.py:14-17).
- The release builds the image for amd64 and pushes it to the private registry (confirmed: deploy/release.sh:42, deploy/release.sh:60). See [Release a version](release-a-version.md).

## The Mac (development)

- **What runs:** PostgreSQL 17 and Odoo in Apple containers (confirmed: dev/start.sh:2, 80-82, 88-91). The Odoo container uses the `dev-test` stage (confirmed: dev/start.sh:69-71).
- It mounts the `addons/` folder of the checkout at `/mnt/extra-addons` and the `oca/` folder at `/mnt/oca` (confirmed: dev/start.sh:89-91) (confirmed: Dockerfile:13). The shipped image has the TecBase modules in `/mnt/tecbase` (confirmed: Dockerfile:34).
- Odoo answers only on the Mac's own address (confirmed: dev/start.sh:89).
- **Databases:** `tecbase`, and `tecbase_demo` with Odoo's demo data (confirmed: dev/start.sh:4, 28). These are development data only. The demo login is for the Mac only (not confirmed: README.md:58).
- The release script `deploy/release.sh` can also run on the Mac, for example for the first release (confirmed: deploy/release.sh:7).
- **Who uses it:** the Host's developers. A Business never uses the Mac.

## GitHub Actions

- **The tests.** A push to a branch named `ci/...` or `ci-full/...` starts them (confirmed: .github/workflows/test.yml:13). The tests of the modules run on GitHub's arm64 Ubuntu servers, in parts side by side (confirmed: .github/workflows/test.yml:23). A small wrapper stands in for Apple's `container` and calls Docker (confirmed: .github/workflows/test.yml:7).
- A `ci/` run writes a PASS line when every part passed. A `ci-full/` run runs every test of every module, the shipped image alone, and Odoo's till tests (confirmed: .github/workflows/test.yml:2-5).
- **The life of a server.** The job `deploy` runs in each of these runs, on an amd64 server with Ubuntu 24.04 and on one with 26.04 (confirmed: .github/workflows/test.yml:54). It uses the one line, the setup, and each `tecbase` command, with a test certificate and an image that it builds itself.
- **The release.** A pushed version tag such as `v1.0.1` starts it (confirmed: .github/workflows/release.yml:7). The tests push no image: they run the release script with `--dry-run` (confirmed: .github/workflows/test.yml:81).
- The test workflow can only read the repo (confirmed: .github/workflows/test.yml:15). The release can also write the package (confirmed: .github/workflows/release.yml:10).
- **Who uses it:** the Host's developers. They start a test run from the Mac with `dev/github-test.sh` (confirmed: dev/github-test.sh:2-6). The owner of TecBase starts a release.

There is no lasting test server. GitHub makes a new one for each run and removes it after that. What it cannot prove is on the [go-live check list](set-up-a-business.md#go-live-check-list).

## The server of a Business

- **What runs:** one server for each Business, with its own database (confirmed: deploy/tecbase.sh:228). Docker runs three containers: PostgreSQL 17, TecBase and Caddy. Caddy gives the HTTPS, and only Caddy has open ports (confirmed: deploy/tecbase.sh:279). Each container starts again after a reboot, unless a command stopped it (confirmed: deploy/tecbase.sh:268).
- **The system:** Ubuntu 24.04 or 26.04 (confirmed: deploy/tecbase.sh:161) on amd64 (confirmed: deploy/release.sh:42).
- **Files:** `/opt/tecbase/` holds the settings and the passwords, for root only (confirmed: deploy/tecbase.sh:13). Docker volumes hold the database, the uploaded files and the certificate (confirmed: deploy/tecbase.sh:282). `/var/backups/tecbase/` holds the backups (confirmed: deploy/tecbase.sh:24).
- **Who uses it:**
  - The Host's operator: root on the server, and the `tecbase` commands.
  - The Business admin: the users, the Settings, the TecBase apps switches and the daily backup switch (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-26) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215).
  - The Business's staff: Odoo's own access groups for each app (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215), and TecBase's own right **Kitchen**, which adds only the Kitchen Display (confirmed: addons/tecbase_kitchen/security/kitchen_security.xml:9-13) (confirmed: test TestKitchenApp.test_who_sees_the_app).
  - The Business's Customers: the portal, on invitation only (confirmed: addons/tecbase/data/tecbase_data.xml:41-42).
- The guides: [Set up a Business](set-up-a-business.md), [Update a Business](update-a-business.md), [Restore a backup](restore-a-backup.md), [Install a module](install-a-module.md), [Set up the email](set-up-email.md), [Release a version](release-a-version.md).
