# Docs map

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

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
| What comes next? | [ROADMAP.md](../ROADMAP.md); [the v1.0.1 backlog](design/v1.0.1-backlog.md) |
| What runs where? | [Environments](operations/environments.md) (draft) |
| How does the Host set up a Business for a customer? | [Set up a Business](operations/set-up-a-business.md) (draft) |
| How does the Host update a Business, or roll an update back? | [Update a Business](operations/update-a-business.md) (draft) |
| How does the Host restore a backup? | [Restore a backup](operations/restore-a-backup.md) (draft) |
| How does the Host add a module to a Business? | [Install a module](operations/install-a-module.md) (draft) |
| What does a word mean? | [TecBase language](../GLOSSARY.md) |
| Which OCA modules are in the repo, and from which commit? | [OCA modules](../oca/README.md) |
| How was TecBase designed, and in which runs is it built? | [Design index](design/README.md) |

The operator pages are drafts: run 10 builds the deploy commands that they mark "planned: run 10", and tests the pages on a test VM.

## By reader

- **Newcomer (a developer):** [README](../README.md), [ARCHITECTURE.md](../ARCHITECTURE.md), the [functional specification](reference/tecbase-fsd.md), [TecBase language](../GLOSSARY.md).
- **Operator (the Host):** [Environments](operations/environments.md), [Set up a Business](operations/set-up-a-business.md), [Update a Business](operations/update-a-business.md), [Restore a backup](operations/restore-a-backup.md), [Install a module](operations/install-a-module.md).
- **Owner:** [ROADMAP.md](../ROADMAP.md), [CHANGELOG.md](../CHANGELOG.md), the [decision log](decisions.md), [SPEC.md](../SPEC.md), [OWNERS.md](../OWNERS.md).
- **Agent:** the agent file ([AGENTS.md](../AGENTS.md)), this map, [ARCHITECTURE.md](../ARCHITECTURE.md), [Interfaces](reference/interfaces.md), [Data](reference/data.md).

## By kind

- **How-to (operations):** [Set up a Business](operations/set-up-a-business.md), [Update a Business](operations/update-a-business.md), [Restore a backup](operations/restore-a-backup.md), [Install a module](operations/install-a-module.md).
- **Reference:** [Functional specification](reference/tecbase-fsd.md), [Interfaces](reference/interfaces.md), [Data](reference/data.md), [Environments](operations/environments.md), [SPEC.md](../SPEC.md), [TecBase language](../GLOSSARY.md), [OCA modules](../oca/README.md).
- **Explanation:** [ARCHITECTURE.md](../ARCHITECTURE.md).
- **Logs:** [CHANGELOG.md](../CHANGELOG.md), the [decision log](decisions.md).
- **Records:** the [design index](design/README.md) lists the design records. Research from 2026-12-08:
  - [OCA replacements](research/2026-12-08-oca-replacements-research.md)
  - [Odoo AI workflow](research/2026-12-08-odoo-ai-workflow-research.md)
  - [Screen inventory](research/2026-12-08-screen-inventory.md)

## How we keep docs

- Each fact has one home. Other pages link to it and do not copy it.
- Each living page starts with a status line. "Reviewed" is the day a person read the whole page against the code.
- A page with a date in its name is a record: it keeps its words.
- `tools/check_docs.py` checks the links, the status lines, this map and the names. GitHub runs it on each push.
