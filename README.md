# TecBase

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

TecBase is a business system for companies in Malaysia. One program in the browser holds the sales, purchases, stock, invoices and expenses of a company, and the till of its shop or restaurant. It starts with Malaysia's chart of accounts. The staff use it on a computer or a phone, in Light or Dark, and quotations, invoices and receipts carry the company's own name and logo. TecBase is built on Odoo 20 Community, and each company has its own server and its own data.

## Deployment

One line installs TecBase on a server and starts its setup.

You need:

- A new server with **Ubuntu 24.04 or 26.04**, an Intel or AMD 64-bit processor, at least 15 GB of free disk (we advise a disk of 40 GB) and a public IP address ([what you need](docs/operations/set-up-a-business.md#what-you-need))
- A domain name that points at the server ([how the internet reaches it](docs/operations/set-up-a-business.md#choose-how-the-internet-reaches-the-server))
- The registry token, because the TecBase image is private ([make the token](docs/operations/set-up-a-business.md#make-the-registry-token))

Log in to the server, paste this line and press Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/Rex57/tecbase-prototype/main/deploy/install.sh | sudo bash
```

The setup asks for the company, its owner, the domain and the token, one question at a time. Then it installs TecBase with HTTPS. At the end it shows the address, the owner's login and the first password. It shows the password only once, so save it.

### The tecbase command

The one line also puts the `tecbase` command on the server. Run it with `sudo`:

| Command | What it does | Example |
|---|---|---|
| `setup` | Sets up the company on this server; run it again to change an answer | `sudo tecbase setup` |
| `status` | Shows the version, the health and the backups | `sudo tecbase status` |
| `update` | Updates to the newest version, or to the one you name | `sudo tecbase update` |
| `install` | Installs an Odoo module | `sudo tecbase install hr_holidays` |
| `backup` | Makes a backup now | `sudo tecbase backup` |
| `restore` | Puts a backup back | `sudo tecbase restore /var/backups/tecbase/<file>.zip` |
| `logs` | Shows the latest log lines of Odoo | `sudo tecbase logs --lines 500` |
| `help` | Shows this list | `sudo tecbase help` |

`sudo tecbase update` updates both the ERP and the `tecbase` command itself.

The guides: [set up a Business](docs/operations/set-up-a-business.md), [email](docs/operations/set-up-email.md), [update](docs/operations/update-a-business.md), [back up and restore](docs/operations/restore-a-backup.md), [install a module](docs/operations/install-a-module.md), [release a version](docs/operations/release-a-version.md).

## Development

You develop TecBase on a Mac with Apple's [`container`](https://github.com/apple/container) program. The first start needs an internet connection: it downloads Odoo and builds the image.

### Start

1. Open this folder in the Terminal.
2. Start TecBase with the demo data:

   ```bash
   dev/start.sh --demo
   ```

3. Open <http://127.0.0.1:8069/web/login?db=tecbase_demo>.
4. Log in with `admin` / `admin`. This login is for your own Mac only.

For a database with no demo data, give it a name. It has Malaysia's chart of accounts:

```bash
dev/start.sh --db my_company
```

### Get a new version

1. Get the new files:

   ```bash
   git pull
   ```

2. Run the same `dev/start.sh` command again. It also updates the database. Without this step you see the old screens.

### Test

Test one module on the Mac, in a test database of its own:

```bash
dev/test.sh tecbase_form_dialog
```

Run every test on GitHub, for a commit:

```bash
dev/github-test.sh <commit>
```

This command pushes the commit to a test branch, so it needs write access to the repo.

### Stop

```bash
container stop tecbase-dev-odoo tecbase-dev-db
```

Your data stays. `dev/start.sh` starts TecBase again.

### The code

- `addons/tecbase`: the product, with its apps, menus, figures and settings
- `addons/tecbase_theme`: the look, in Light and Dark, and the Apps home
- `addons/tecbase_form_dialog`: each record opens in a pop-up over its list
- `addons/tecbase_kitchen`: the Kitchen Display of a bar or restaurant
- `deploy/`: the one line, the `tecbase` command and the release script

Read next:

- [AGENTS.md](AGENTS.md): the commands, the rules and the traps
- [ARCHITECTURE.md](ARCHITECTURE.md): how the parts fit, and where the code is
- [Docs map](docs/README.md): every page, by question and by reader
- [Design](docs/design/2026-12-08-tecbase-base-design.md) and [run plan](docs/design/2026-12-08-tecbase-base-run-plan.md): why it is built so, and in which steps
- [Words we use](GLOSSARY.md)
