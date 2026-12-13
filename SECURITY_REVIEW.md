# Security review (Phase 12, 2026-12-01)

A review of the whole site before launch: what protects it, what was fixed in this review, and what is left for the person running the server.

## How it was checked

- `manage.py check --deploy` with the production settings: no issues. The only silenced check is HSTS preload, which is deliberately off until the domain is settled.
- Reading every view that writes data or shows private data, looking for missing permission checks, ownership checks, CSRF exemptions, open redirects and unescaped output.
- Automated tests for the risky paths (see `ACCEPTANCE.md`). In particular, `test_every_private_entry_point_refuses_another_customer` walks every customer page and action as another customer.

## What protects the site

| Area | Protection |
|---|---|
| Access | Every staff view uses `staff_required` / `owner_required` on the server; customer data is always loaded through the owner (`_own_requests`, `invoices_visible_to`). The system admin only admits business staff. Role changes are owner-only and audited. |
| Sign-in | django-allauth with rate limits on failed logins, sign-up, password reset and confirmation emails; no account enumeration; secure, HttpOnly, SameSite cookies; HTTPS with HSTS in production. |
| Forms | CSRF on every form; every command is idempotent (submission keys) and locks its rows, so double clicks and races can't duplicate orders, bookings, payments or discount uses. |
| Browser | Strict Content-Security-Policy (only this site's scripts, styles, images and fonts; no inline scripts), `X-Frame-Options: DENY`, `nosniff`, same-origin referrer. Templates escape all customer text. |
| Uploads | JPEG/PNG/WebP only, 8 MB and 4 per message, decoded and re-encoded with metadata stripped, random private names, served only after an ownership check, held until moderated (also when the scanner is down). Upload and chat rate limits. |
| Payments | The site never asks for a bKash PIN or code, only the transaction ID; a transaction ID counts once (database constraint); verification is staff-only, locked and idempotent; refunds are capped at what was received. |
| Money records | Invoices are immutable snapshots; payments, refunds, beauty receipts, discount codes, expenses, reviews and role changes write audit entries (with the request ID). Receipts are voided, never deleted; deleted expenses keep a copy in the audit log. |
| AI assistant | Runs on your own machine, bound to localhost; it only receives published facts and recent messages with phone numbers, emails, links and transaction IDs removed; replies quoting unknown prices or making commitments are blocked; it can't take any action. |
| Data exports | CSV downloads are staff-only and cells that could run as spreadsheet formulas are neutralised. |
| Search engines | Private pages, sign-in, cart and checkout are disallowed in robots.txt and marked noindex. |

## Fixed or added in this review

- **Discount code guessing**: checkout now allows 10 code attempts per account per 15 minutes.
- **Request IDs**: every response carries `X-Request-ID`; it is in every log line, in audit entries and on the error page, so a customer's report can be matched to the log.
- **Error alerts**: in production, server errors, background jobs that fail for good and emails that can't be sent are emailed to `DJANGO_ADMIN_EMAILS`.
- **Worker monitoring**: `/healthz/worker/` returns 503 when emails or jobs are overdue (counts only, nothing private). Point an uptime monitor at it alongside `/healthz/`.
- **Safe redirects**: the review moderation form only redirects back within the site.

## Left for launch (owner / server)

1. Before going live, check dependencies for known vulnerabilities: `uv run --with pip-audit pip-audit`. Repeat with each update.
2. Set `DJANGO_ADMIN_EMAILS` and a transactional email provider, so the error alerts actually arrive.
3. Add an uptime monitor for `https://<domain>/healthz/` and `https://<domain>/healthz/worker/`.
4. Copy backups off the server (deploy/README.md) and run `deploy/verify_backup.sh` on one before launch.
5. Use long, unique passwords for the owner and manager accounts. Two-factor sign-in for staff isn't built yet; consider it if more people get staff access.
6. Keep `BKASH_RECIPIENT_NUMBER` on a business-suitable account and leave website checkout off until the policies are final (the launch check enforces both).
7. Never expose the Ollama port publicly; the live site should keep the assistant off unless it can reach a private model server.
