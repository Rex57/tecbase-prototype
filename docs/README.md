# Docs map

> Status: current · Owner: Rex57 · Reviewed: 2026-12-23

This page sends you to the page that answers your question. It holds no facts of its own.

## By question

| Question | Page |
|---|---|
| What is TecBase, and how do I start it on a Mac for development? | [README](../README.md) |
| How is TecBase tested, and where do the tests run? | [ARCHITECTURE.md, The GitHub test workflow](../ARCHITECTURE.md#the-github-test-workflow); [Interfaces, the dev commands](reference/interfaces.md) |
| What does the product do, screen by screen and rule by rule? | [Functional specification](reference/tecbase-fsd.md) |
| Which errors are Odoo's own, and not fixed by TecBase? | [Functional specification, Known limits](reference/tecbase-fsd.md#known-limits-odoos-own-errors) |
| Which modules does TecBase install, with their depends and licence? | [ARCHITECTURE.md, The modules and their depends](../ARCHITECTURE.md#the-modules-and-their-depends) |
| How do the parts fit, and where is the code? | [ARCHITECTURE.md](../ARCHITECTURE.md) |
| Which routes, server methods, settings and dev commands are there? | [Interfaces](reference/interfaces.md) |
| Which models, fields and data does TecBase add, and where is data kept? | [Data](reference/data.md) |
| Which rules must always hold? | [SPEC.md](../SPEC.md) (draft) |
| What was decided, and why? | [Decision log](decisions.md) (draft) |
| Who owns what? | [OWNERS.md](../OWNERS.md) (draft) |
| What is done? | [CHANGELOG.md](../CHANGELOG.md) |
| What comes next? | [ROADMAP.md](../ROADMAP.md); [the v1.0.2 backlog](design/v1.0.2-backlog.md) |
| What runs where? | [Environments](operations/environments.md) |
| How does the Host set up a Business for a customer? | [Set up a Business](operations/set-up-a-business.md) |
| What must work before a Business goes live? | [Go-live check list](operations/set-up-a-business.md#go-live-check-list) |
| How does a Business send email? | [Set up the email](operations/set-up-email.md) |
| How does the Host update a Business, or what happens when an update fails? | [Update a Business](operations/update-a-business.md) |
| What must the Host do after a stop or a power loss? | [After a stop or a power loss](operations/update-a-business.md#after-a-stop-or-a-power-loss) |
| How does the Host back up and restore a Business? | [Back up and restore a Business](operations/restore-a-backup.md) |
| How does the Host add a module to a Business? | [Install a module](operations/install-a-module.md) |
| How does a restaurant set up and use the Kitchen Display? | [Set up and use the Kitchen Display](operations/set-up-the-kitchen-display.md) |
| How does the owner make a new version? | [Release a version](operations/release-a-version.md) |
| What does a word mean? | [TecBase language](../GLOSSARY.md) |
| Which OCA modules are in the repo, and from which commit? | [OCA modules](../oca/README.md) |
| How was TecBase designed, and in which runs is it built? | [Design index](design/README.md) |

GitHub tests the commands of the operator pages on real Ubuntu servers in each test run. A server with a real domain is the first point of the [go-live check list](operations/set-up-a-business.md#go-live-check-list).

## By reader

- **Newcomer (a developer):** [README](../README.md), [ARCHITECTURE.md](../ARCHITECTURE.md), the [functional specification](reference/tecbase-fsd.md), [TecBase language](../GLOSSARY.md).
- **Operator (the Host):** [Environments](operations/environments.md), [Set up a Business](operations/set-up-a-business.md), [Set up the email](operations/set-up-email.md), [Update a Business](operations/update-a-business.md), [Restore a backup](operations/restore-a-backup.md), [Install a module](operations/install-a-module.md).
- **Owner:** [Release a version](operations/release-a-version.md), [ROADMAP.md](../ROADMAP.md), [CHANGELOG.md](../CHANGELOG.md), the [decision log](decisions.md), [SPEC.md](../SPEC.md), [OWNERS.md](../OWNERS.md).
- **The people of a Business (a manager, a cook, a cashier):** [Set up and use the Kitchen Display](operations/set-up-the-kitchen-display.md).
- **Agent:** the agent file ([AGENTS.md](../AGENTS.md)), this map, [ARCHITECTURE.md](../ARCHITECTURE.md), [Interfaces](reference/interfaces.md), [Data](reference/data.md).
- **Tester (the QA team):** [CHANGELOG.md](../CHANGELOG.md), the [functional specification](reference/tecbase-fsd.md), the [v1.0.2 backlog](design/v1.0.2-backlog.md).

## By kind

- **How-to (operations):** [Set up a Business](operations/set-up-a-business.md), [Set up the email](operations/set-up-email.md), [Update a Business](operations/update-a-business.md), [Restore a backup](operations/restore-a-backup.md), [Install a module](operations/install-a-module.md), [Release a version](operations/release-a-version.md), [Set up and use the Kitchen Display](operations/set-up-the-kitchen-display.md).
- **Reference:** [Functional specification](reference/tecbase-fsd.md), [Interfaces](reference/interfaces.md), [Data](reference/data.md), [Environments](operations/environments.md), [SPEC.md](../SPEC.md), [TecBase language](../GLOSSARY.md), [OCA modules](../oca/README.md).
- **Explanation:** [ARCHITECTURE.md](../ARCHITECTURE.md).
- **Logs:** [CHANGELOG.md](../CHANGELOG.md), the [decision log](decisions.md).
- **Records:** the [design index](design/README.md) lists the design records. Research from 2026-12-08:
  - [OCA replacements](research/2026-12-08-oca-replacements-research.md)
  - [Odoo AI workflow](research/2026-12-08-odoo-ai-workflow-research.md)
  - [Screen inventory](research/2026-12-08-screen-inventory.md)
  - [CRM UI feature gap](research/2026-12-23-crm-ui-feature-gap.md) (2026-12-23)

## How we keep docs

- Each fact has one home. Other pages link to it and do not copy it.
- Each living page starts with a status line. "Reviewed" is the day a person read the whole page against the code.
- A page with a date in its name is a record: it keeps its words.
- `tools/check_docs.py` checks the links, the status lines, this map and the names. GitHub runs it on each push.
