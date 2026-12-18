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

**Does the Business use Microsoft 365?** Do step 2, and then the part [Microsoft 365](#microsoft-365) in place of steps 1 and 3.

The Business uses its own email service, such as Google Workspace or the email of its domain company. Ask its provider, or read its help page for "SMTP":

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

## Microsoft 365

Microsoft 365 does not go on with a user name and a password for SMTP. At the end of December 2026 Microsoft switches that way off by default, and an admin can switch it on again only for some time. New Microsoft 365 customers after that date do not get it by default ([Microsoft's timeline](https://techcommunity.microsoft.com/blog/exchange/updated-exchange-online-smtp-auth-basic-authentication-deprecation-timeline/4489835)). So TecBase logs in with Microsoft's own login (OAuth).

**This part was not tested with a real Microsoft account.** The steps in Microsoft's pages come from Odoo's page [Connect Microsoft Outlook 365 to Odoo using Azure OAuth](https://www.odoo.com/documentation/19.0/applications/general/email_communication/azure_oauth.html). The names in TecBase come from the source of Odoo's module `microsoft_outlook` (inferred: read in Odoo 20's source, which is not in this repo).

### Prepare the mailbox

The admin of the Business's Microsoft 365 does these steps.

1. Make a mailbox with a licence for TecBase only: `notifications@example.com`, with the domain of the Business. Use the name `notifications`: TecBase sends from that address by default.
2. Give the mailbox the second address (alias) `catchall@example.com`. Replies to the emails of TecBase go there. Without it, the reply of a customer does not arrive.
3. In the [Microsoft 365 admin center](https://admin.microsoft.com), open **Users**, then **Active users**, then this mailbox, then **Mail**, then **Manage email apps**.
4. Tick **Authenticated SMTP** and save. Microsoft's "security defaults" switch it off for the whole company ([Microsoft's page](https://learn.microsoft.com/en-us/exchange/clients-and-mobile-in-exchange-online/authenticated-client-smtp-submission)). When they are on, ask the Microsoft 365 admin how to go on.

### Make the app in Microsoft's portal

1. Open the [Azure portal](https://portal.azure.com) as an admin, and go to **Microsoft Entra ID**.
2. Click **Add**, then **App registration**. Write a name, such as `TecBase`.
3. Under **Supported account types**, choose the accounts in **any** organizational directory **and** personal Microsoft accounts.
4. Under the redirect address, choose **Web** and write this address, with the domain of TecBase:

   ```text
   https://erp.example.com/microsoft_outlook/confirm
   ```

5. Click **Register**.
6. Open **API permissions**, then **Add a permission**, then **Microsoft Graph**, then **Delegated permissions**. Add `SMTP.Send`. `User.Read` is there already. Odoo's page also adds `IMAP.AccessAsUser.All`: only for incoming email, which this guide does not set up.
7. Go back to **Overview**, and click the link at **Managed application in local directory**. Open **Users and groups**, and add the mailbox of TecBase.
8. Go back to the app's **Overview**, and copy the **Application (client) ID**.
9. Open **Certificates & secrets**, and click **New client secret**. Choose the latest end date, and write that date in your calendar. When the secret ends, TecBase sends no email until it has a new one.
10. Copy the **Value** of the secret at once. Microsoft shows it once. You do not need the **Secret ID**.

### Connect TecBase

The admin of the Business does these steps, at `https://` and the domain of TecBase.

1. Open **Settings**, and go to **Emails**.
2. Tick **Use Custom Email Servers**.
3. In **Alias Domain**, write the domain after the @, such as `example.com`, and choose **Create**.
4. Under **Use an Outlook Server**, fill in **ID** with the client ID and **Secret** with the value of the secret. Click **Save**.

   The setup installs the module `microsoft_outlook` with the Base apps. When the two fields are not there, the Host runs `sudo tecbase install microsoft_outlook`.
5. Click **Outgoing Email Servers**, then **New**.
6. Fill in the form:

   | Field | Value |
   |---|---|
   | Name | `Microsoft 365` |
   | Authenticate with | **Outlook OAuth Authentication**. It fills in the server, the port and the encryption |
   | Username | `notifications@example.com` |
   | FROM Filtering | `notifications@example.com`. The form copies it from the user name |

7. Click **Connect your Outlook account**. Log in to Microsoft **as the mailbox of TecBase**, and accept.
8. TecBase opens the form again. It must show **Outlook Token Valid**.

Each email then comes from `notifications@example.com`, with the name of the user who sends it. Go on with step 4.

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
| A text with `5.7.30` or `5.7.139` | Microsoft refuses passwords: use the part [Microsoft 365](#microsoft-365). When you use it already, check **Authenticated SMTP** of the mailbox |
| Another text with `authentication` or `535` | Check the user name. Use an app password |
| `The server refused the sender address ...` | The provider takes only its own addresses. Give the user an email address of the domain, in the settings of the user |
| The email is in the spam folder | Check SPF and DKIM again, with step 4 of the test |

## Related pages

- [Set up a Business](set-up-a-business.md)
- [Update a Business](update-a-business.md#health-check)
