# TecBase

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

TecBase is Odoo 20 Community with the TecBase theme, in Light and Dark.

## What you need

- A Mac with Apple's [`container`](https://github.com/apple/container) program.
- An internet connection for the first start: it downloads Odoo and builds the image.

## Start

1. Open this folder in the Terminal.
2. Start TecBase with the demo data:

   ```bash
   dev/start.sh --demo
   ```

3. Open <http://127.0.0.1:8069/web/login?db=tecbase_demo>.
4. Log in with `admin` / `admin`. This login is for your own Mac only.

## Get a new version

1. Get the new files:

   ```bash
   git pull
   ```

   If you downloaded a ZIP file, download it again.

2. Run `dev/start.sh --demo` again. It also updates the database. Without this step you see the old screens.

## An empty database

```bash
dev/start.sh --db my_company
```

The database `my_company` has no demo data. It has the chart of accounts for Malaysia.
A database without demo data that was made before 16 December 2026 has no chart of accounts: make a new one.

## Stop

```bash
container stop tecbase-dev-odoo tecbase-dev-db
```

Your data stays. `dev/start.sh --demo` starts TecBase again.

## More

- [Docs map](docs/README.md): every page, by question and by reader
- For a customer (a Business): [Set up a Business](docs/operations/set-up-a-business.md), the Host's guide (a draft until run 10)
- [Design](docs/design/2026-12-08-tecbase-base-design.md)
- [Run plan](docs/design/2026-12-08-tecbase-base-run-plan.md): what is built, and what comes next
- [Words we use](GLOSSARY.md)
