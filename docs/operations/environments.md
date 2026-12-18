# Environments

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

This page says what runs where, and who uses each place. It is for the Host's operator and the developers.

**Draft.** The test VM and the Business VMs come with run 10, which tests the runbooks on a test VM (planned: run 10) (not confirmed: plan only, docs/design/2026-12-08-tecbase-base-run-plan.md:106-111).

## Overview

Each row sums up a section below. The sections give the evidence for each claim.

| Place | What runs there | Who uses it | Data of a Business |
|---|---|---|---|
| The Mac | The development containers, the tests, the release script (planned: run 10) | The Host's developers | None: development and demo databases only |
| GitHub Actions | The full test run of a commit | The Host's developers | None: test databases only |
| The test VM (planned: run 10) | The same image and setup as a Business VM | The Host's operator and developers | None |
| Each Business VM (planned: run 10) | Odoo with the TecBase image, PostgreSQL 17, the backups | The Host's operator, the Business's users, its Customers on the portal | The Business's own data |

```mermaid
flowchart LR
  M[The Mac: development] -->|push to a ci/ branch| G[GitHub Actions: tests]
  M -->|release, planned: run 10| R[(The Host's container registry)]
  R --> T[The test VM]
  T -->|the tests pass| B[Each Business VM]
```

Figure: a version goes from the Mac to the test VM, and then to each Business VM. GitHub Actions only tests it.

## The image

- One image runs on the Mac and on every VM. It is Odoo 20 Community of a fixed date, with the TecBase and OCA modules (confirmed: Dockerfile:1-3).
- The shipped image is the default stage. It copies `addons/` and `oca/` and has no browser (confirmed: Dockerfile:30-33) (confirmed: dev/test.sh:192).
- The `dev-test` stage adds Chromium for Odoo's browser tests. Only the Mac and GitHub Actions use it (confirmed: Dockerfile:16-28).
- The image's version is its tag. An image built with no version shows "TecBase dev" (confirmed: Dockerfile:4-6) (confirmed: addons/tecbase_theme/models/ir_http.py:14-17).
- The release builds the image for amd64 and pushes it to the Host's GitHub container registry (planned: run 10) (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:116, 127).

## The Mac (development)

- **What runs:** PostgreSQL 17 and Odoo in Apple containers (confirmed: dev/start.sh:2, 80-82, 88-91). The Odoo container uses the `dev-test` stage (confirmed: dev/start.sh:69-71).
- It mounts the `addons/` and `oca/` folders of the checkout at the places where the image copies them (confirmed: dev/start.sh:89-91) (confirmed: Dockerfile:13).
- Odoo answers only on the Mac's own address (confirmed: dev/start.sh:89).
- **Databases:** `tecbase`, and `tecbase_demo` with Odoo's demo data (confirmed: dev/start.sh:4, 28). These are development data only. The demo login is for the Mac only (not confirmed: README.md:20).
- The release script `deploy/release.sh` runs on the Mac. It runs the tests, builds the image, pushes it, and updates the test VM (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:127).
- **Who uses it:** the Host's developers. A Business never uses the Mac.

## GitHub Actions (tests)

- **What runs:** the test run of a commit, on a push to a branch named `ci/...` or `ci-full/...` (confirmed: .github/workflows/test.yml:10-12).
- It runs on GitHub's arm64 Ubuntu runners (confirmed: .github/workflows/test.yml:22). A small wrapper stands in for Apple's `container` and calls Docker (confirmed: .github/workflows/test.yml:6, 33-36).
- A `ci/` run runs `dev/test.sh` in parts, side by side, and writes a PASS line when every part passed (confirmed: .github/workflows/test.yml:2-3, 19-85).
- A `ci-full/` run runs every test of every module, the shipped image alone, and Odoo's till tests (confirmed: .github/workflows/test.yml:3-5, 87-163). The image test starts the shipped image with no folder mounted (confirmed: dev/test.sh:8, 186).
- The workflow can only read the repo (confirmed: .github/workflows/test.yml:13-14). It pushes no image and deploys nothing (inferred: the workflow has no registry step and no deploy step).
- **Who uses it:** the Host's developers. They start a run from the Mac with `dev/github-test.sh` (confirmed: dev/github-test.sh:2-6).

## The test VM

- **What runs:** an Ubuntu LTS VM of the Host, set up with the same steps as a Business VM (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-run-plan.md:11, 108).
- The release updates the test VM first. The click test and the flow tests must pass there before a Business VM gets the version (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:210).
- Run 10 tests the setup, an update and a restore on it (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:245).
- **Who uses it:** the Host's operator and the developers. It holds no data of a real Business (inferred: it is a test VM).

## Each Business VM

- **What runs:** one VM for each Business, with its own database (not confirmed: design only, docs/design/2026-12-08-tecbase-base-design.md:8). Docker runs two containers: PostgreSQL 17 and the TecBase image, with restart always and log rotation (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:121).
- **Files:** `/opt/tecbase/` holds the compose file, the Odoo config file and the passwords, for root only. The Docker volumes `tecbase-db` and `tecbase-data` hold the database and the uploaded files. `/var/backups/tecbase` holds the backups (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:145, 150).
- **Who uses it:**
  - The Host's operator: root on the VM, the Odoo master password and the `tecbase` commands (planned: run 10) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215).
  - The Business admin: the users, the Settings, the TecBase apps switches and the daily backup switch (confirmed: addons/tecbase/views/res_config_settings_views.xml:9-26) (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215).
  - The Business's staff: Odoo's own access groups for each app (not confirmed: docs/design/2026-12-08-tecbase-base-design.md:215).
  - The Business's Customers: the portal, on invitation only (confirmed: addons/tecbase/data/tecbase_data.xml:41-42).
- The runbooks: [Set up a Business](set-up-a-business.md), [Update a Business](update-a-business.md), [Restore a backup](restore-a-backup.md), [Install a module](install-a-module.md).
