# Who owns what

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 1854b79f951abe98551cead01cce2fbe85906302

## About this page

This page is a proposal. The owner confirms each entry.

The repo has no CODEOWNERS file (not confirmed: git ls-files lists none, and the root, docs and .github folders hold none). So each owner below follows from the git history and from the owner line of the design pages.

## Owners

| Area | Owner | Evidence |
|---|---|---|
| The whole repo | Rex57 | (inferred: every one of the 319 commits has the author Rex57, from git log) |
| `addons/tecbase/` (the product module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase/__manifest__.py:6) |
| `addons/tecbase_theme/` (the look module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase_theme/__manifest__.py:6) |
| `addons/tecbase_form_dialog/` (the pop-up module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase_form_dialog/__manifest__.py:6) |
| `oca/auto_backup/` (an unchanged OCA copy) | Rex57 keeps the copy. The OCA project owns the code | (inferred: oca/README.md:7 names the OCA source and commit, and the repo copy follows the Host's rule KEEP-5) |
| `Dockerfile` and the image | Rex57 | (inferred: the commit author is Rex57. The image name and version are the Host's choice, at Dockerfile:2-6) |
| `dev/` (local start, test and screen scripts) | Rex57 | (inferred: the commit author is Rex57, and dev/start.sh:3-4 is the owner's start script) |
| `.github/workflows/` (the test workflow) | Rex57 | (inferred: the commit author is Rex57. The workflow runs on test branches only, at .github/workflows/test.yml:10-12) |
| `docs/design/` (the design, the run plan, the backlog) | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-design.md:3) |
| The run plan | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-run-plan.md:3) |
| Open design questions | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-design.md:260) |
| `docs/research/`, `README.md`, `GLOSSARY.md` | Rex57 | (inferred: the commit author is Rex57, and no other owner is named) |
| `deploy/` (setup, update and release scripts) | Rex57, when run 10 builds it | (not confirmed: the folder does not exist at this commit) |

## Open questions

- Does the owner want a CODEOWNERS file? The repo has none.
- Does the owner want the manifest author "TecBase" to name a person or a company?
