# Docs map

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

This page sends you to the page that answers your question. It holds no facts of its own.

## By question

| Question | Page |
|---|---|
| What is TecBase, and how do I start it on a Mac for development? | [README](../README.md) |
| What does the product do, screen by screen and rule by rule? | docs/reference/tecbase-fsd.md (not written yet) |
| How do the parts fit, and where is the code? | ARCHITECTURE.md (not written yet) |
| Which routes, server methods, settings and dev commands are there? | docs/reference/interfaces.md (not written yet) |
| Which models, fields and data does TecBase add? | docs/reference/data.md (not written yet) |
| Which rules must always hold? | SPEC.md (not written yet) |
| What was decided, and why? | docs/decisions.md (not written yet) |
| Who owns what? | OWNERS.md (not written yet) |
| What is done, and what comes next? | ROADMAP.md (not written yet); [the v1.0.1 backlog](design/v1.0.1-backlog.md) |
| What changed in each release? | CHANGELOG.md (not written yet) |
| What runs where? | docs/operations/environments.md (not written yet) |
| How does the Host set up, update, restore or extend a Business? | docs/operations/ (not written yet) |
| What does a word mean? | [TecBase language](../GLOSSARY.md) |
| Which OCA modules are in the repo, and from which commit? | [OCA modules](../oca/README.md) |
| How was TecBase designed, and in which runs is it built? | [Design index](design/README.md) |

## By reader

- **Newcomer (a developer):** [README](../README.md), then ARCHITECTURE.md, then the FSD, then [TecBase language](../GLOSSARY.md).
- **Operator (the Host):** environments, then the runbooks in docs/operations/.
- **Owner:** ROADMAP.md, CHANGELOG.md, docs/decisions.md, SPEC.md, OWNERS.md.
- **Agent:** the agent file, then this map, then ARCHITECTURE.md and the references.

## By kind

- **Reference:** [TecBase language](../GLOSSARY.md), [OCA modules](../oca/README.md).
- **Records:** the [design index](design/README.md) lists the design records. Research from 2026-12-08:
  - [OCA replacements](research/2026-12-08-oca-replacements-research.md)
  - [Odoo AI workflow](research/2026-12-08-odoo-ai-workflow-research.md)
  - [Screen inventory](research/2026-12-08-screen-inventory.md)

## How we keep docs

- Each fact has one home. Other pages link to it and do not copy it.
- Each living page starts with a status line. "Reviewed" is the day a person read the whole page against the code.
- A page with a date in its name is a record: it keeps its words.
- The docs gate checks the links, the status lines, this map and the names.
