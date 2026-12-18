# Set up the email

> Status: current · Owner: Rex57 · Reviewed: 2026-12-18

Commit: 74b79b87dee73d47443fbba044f367731ae23cc3

This guide is for the Host's operator and the admin of the Business. It connects TecBase to the email service of the Business, so that invitations, quotations and invoices reach their readers.

The setup does not ask for an email server. Do these steps after the [setup](set-up-a-business.md) and before the Business goes live. GitHub's test sends no real email: the test email below is the first proof.

## What fails without it

- A new user gets no invitation, and a user who forgot the password gets no link.
- A quotation, an invoice or a receipt that a user sends by email does not leave TecBase.
- The Business gets no notifications by email.
- `sudo tecbase status` shows `no outgoing email server` (confirmed: deploy/tecbase.sh:445).

TecBase sends no email by itself from the server: most receivers refuse email from such a server (inferred: how email providers treat unknown servers).

## Step 1: get the values from the email provider

The Business uses its own email service, such as Google Workspace, Microsoft 365, or the email of its domain company. Ask its provider, or read its help page for "SMTP":

| Value | Example | Your value |
|---|---|---|
| Server name (SMTP) | `smtp.example.com` | |
| Port | `587` or `465` | |
| Encryption | STARTTLS (587) or SSL/TLS (465) | |
| User name | often the full email address | |
| Password | often an app password, not the normal one | |

- Make an address for TecBase only, such as `erp@example.com`. Then a person who leaves does not stop the email.
- Many providers refuse the normal password. Make an **app password** in the account, or use the provider's SMTP relay.
- Do not use port 25. Many server providers block it.

## Step 2: add the DNS records

Without these records, the emails go to the spam folder or do not arrive. Do this on the DNS page of the domain **after the @** of the email address. This can be another domain than that of TecBase.

1. **SPF** says which servers send email for the domain. Open the help page of the provider for "SPF", and copy its value. Add it as a `TXT` record on the domain itself:

   | Type | Name | Value (example) |
   |---|---|---|
   | TXT | `@` | `v=spf1 include:_spf.example-provider.com ~all` |

   A domain has only **one** SPF record. When there is one already, add the `include:...` part to it.
2. **DKIM** signs each email. Switch it on in the admin page of the provider. It shows a name and a long value. Add them as it says, as a `TXT` or a `CNAME` record:

   | Type | Name (example) | Value |
   |---|---|---|
   | TXT | `selector1._domainkey` | `v=DKIM1; k=rsa; p=...` |

3. Wait for an hour. DNS changes need time.
4. Click the check button on the provider's page. It must say that SPF and DKIM are right.

Google and Yahoo also ask a large sender for a **DMARC** record. Start with one that changes nothing: a `TXT` record with the name `_dmarc` and the value `v=DMARC1; p=none`.

## Step 3: add the server in TecBase

The admin of the Business does these steps in TecBase. The names are those of Odoo's own screens (inferred: read in Odoo 20's source, which is not in this repo).

1. Open **Settings**.
2. Go to **Emails**.
3. Tick **Use Custom Email Servers**.
4. Click **Save**.
5. Click **Outgoing Email Servers**.
6. Click **New**.
7. Fill in the form:

   | Field | Value |
   |---|---|
   | Name | The name of the provider |
   | FROM Filtering | The domain after the @, such as `example.com` |
   | Authenticate with | Username |
   | Connection Encryption | For port 587: **TLS (STARTTLS), encryption and validation**. For port 465: **SSL/TLS, encryption and validation** |
   | SMTP Server | The server name |
   | SMTP Port | `587` or `465` |
   | Username, Password | Those of step 1 |

8. Save the form.

## Step 4: test it

1. Click **Test Connection** at the top of the form. It must say `Connection Test Successful!`
2. Invite yourself as a user, with an email address at another provider, such as a private Gmail address.
3. Open that mailbox. The invitation is in the inbox, not in the spam folder.
4. In Gmail, open the email, and then **Show original**. SPF and DKIM must say `PASS`.
5. On the server, look at the status. The line `Email` says `an outgoing email server is set`:

   ```bash
   sudo tecbase status
   ```

   This line shows that a server is set. It does not test the server (confirmed: deploy/tecbase.sh:443).
6. Delete the test user.

## When the test fails

| What you see | What to do |
|---|---|
| `Invalid server name!` | Check the server name for a typing error |
| `No response received. Check server address and port number.` | Check the port. Ask the server's provider whether it blocks outgoing email ports |
| `An SSL exception occurred. ...` | Change the encryption: STARTTLS for 587, SSL/TLS for 465 |
| A text with `authentication` or `535` | Check the user name. Use an app password |
| `The server refused the sender address ...` | The provider takes only its own addresses. Give the user an email address of the domain, in the settings of the user |
| The email is in the spam folder | Check SPF and DKIM again, with step 4 of the test |

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Update a Business](update-a-business.md#health-check)
