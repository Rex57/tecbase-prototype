# Who owns what

> Status: draft · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 4467349e0aa0f18fa5b3abe0bc7235337b42a327

## About this page

This page is a proposal. The owner confirms each entry.

The repo has no CODEOWNERS file (not confirmed: git ls-files lists none, and the root, docs and .github folders hold none). So each owner below follows from the git history and from the owner line of the design pages.

## Owners

| Area | Owner | Evidence |
|---|---|---|
| The whole repo | Rex57 | (inferred: every one of the 374 commits has the author Rex57, from git log) |
| `addons/tecbase/` (the product module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase/__manifest__.py:6) |
| `addons/tecbase_theme/` (the look module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase_theme/__manifest__.py:6) |
| `addons/tecbase_form_dialog/` (the pop-up module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase_form_dialog/__manifest__.py:6) |
| `addons/tecbase_kitchen/` (the Kitchen Display module) | Rex57 | (inferred: the commit author is Rex57. The manifest author is the product name "TecBase", at addons/tecbase_kitchen/__manifest__.py:6) |
| `oca/auto_backup/` (an unchanged OCA copy) | Rex57 keeps the copy. The OCA project owns the code | (inferred: oca/README.md:9 names the OCA source and commit, and the repo copy follows the Host's rule KEEP-5) |
| `Dockerfile` and the image | Rex57 | (inferred: the commit author is Rex57. The image name and version are the Host's choice, at Dockerfile:2-6) |
| `dev/` (local start, test and screen scripts) | Rex57 | (inferred: the commit author is Rex57, and dev/start.sh:3-4 is the owner's start script) |
| `.github/workflows/` (the test, docs and release workflows) | Rex57 | (inferred: the commit author is Rex57. The test workflow runs on test branches only, at .github/workflows/test.yml:11-13. The release workflow runs on a version tag, at .github/workflows/release.yml:5-7) |
| `docs/design/` (the design, the run plan, the backlog) | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-design.md:3) |
| The run plan | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-run-plan.md:3) |
| Open design questions | Rex57 | (confirmed: docs/design/2026-12-08-tecbase-base-design.md:260) |
| `docs/research/`, `README.md`, `GLOSSARY.md` | Rex57 | (inferred: the commit author is Rex57, and no other owner is named) |
| `deploy/` (the one line, the `tecbase` command and the release script) | Rex57 | (inferred: the commit author is Rex57, and the image is in the owner's registry, at deploy/tecbase.sh:15) |

## Open questions

- Does the owner want a CODEOWNERS file? The repo has none.
- Does the owner want the manifest author "TecBase" to name a person or a company?
