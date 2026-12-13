# Deploying Mimy's Touchup

The live site runs as four Docker containers on one small Linux server:

| Container | What it does |
|---|---|
| `caddy` | HTTPS with automatic Let's Encrypt certificates. Serves public images and passes everything else to Django |
| `web` | The Django site (Gunicorn). Applies database migrations when it starts |
| `worker` | Sends emails, checks photos, expires quotes |
| `db` | PostgreSQL 17.7 |

Customer photos are kept in their own `private` volume. Caddy never sees it, and Django serves each photo only after checking who is asking.

## What you need first

- A Linux VPS: 2 GB RAM, 1–2 CPUs and 40 GB disk is plenty to start. Ubuntu 24.04 LTS is a safe choice.
- The domain, with DNS **A** (and **AAAA** if the server has IPv6) records for `mimystouchup.com` and `www.mimystouchup.com` pointing at the server.
- A transactional email account that supports SMTP (Brevo, Mailgun, Amazon SES, Postmark…). Add the SPF and DKIM records it gives you to the domain's DNS before going live, or emails will land in spam.
- Somewhere off the server to keep backup copies (see "Backups").

## First deployment

```bash
# On the server, as a user in the docker group
sudo apt install -y docker.io docker-compose-v2 git
git clone <your repository> /srv/mimystouchup && cd /srv/mimystouchup

cp .env.production.example .env.production
nano .env.production            # fill in every value; keep this file private

docker compose -f compose.prod.yml --env-file .env.production up -d --build
docker compose -f compose.prod.yml exec web python manage.py setup_site
docker compose -f compose.prod.yml exec web python manage.py createsuperuser   # the owner
```

Then:

1. Mimy signs up on the site with her own email. Link her account as the artist and business manager with:
   `docker compose -f compose.prod.yml exec web python manage.py setup_site --artist-email her@email`
2. In `/system-admin/`, fill in:
   - Businesses: contact details, about text, portrait, logo, map link and hours
   - each service: price, photo and wording, then tick **Published**
   - portfolio photos
3. Run the checklist until nothing blocks the launch:
   `docker compose -f compose.prod.yml exec web python manage.py launch_check`

Never run `seed_demo` on the live site. It refuses to run unless DEBUG is on.

## Updating to a new version

```bash
cd /srv/mimystouchup
deploy/backup.sh                          # always back up first
git pull
docker compose -f compose.prod.yml --env-file .env.production up -d --build
```

`web` applies migrations as it starts, and `worker` waits until `web` is healthy.

## Backups

`deploy/backup.sh` writes the database and every uploaded file to `backups/<timestamp>/`. It checks that the dump can be read and records SHA-256 checksums. By default it keeps the newest 14.

```bash
crontab -e
15 3 * * *  /srv/mimystouchup/deploy/backup.sh >> /var/log/mimystouchup-backup.log 2>&1
```

**A backup that only lives on the same server is not a backup.** Copy `backups/` somewhere else every night, for example with `rclone sync` to cloud storage, or `restic`, which can also encrypt. The choice depends on the provider.

### Restoring

```bash
deploy/restore.sh backups/20261129T031500Z        # asks you to type "restore"
```

This verifies the checksums, stops `web` and `worker`, replaces the database and uploaded files, and starts them again.

**Check a backup without touching anything** (restores the dump into a temporary database, compares every table's row count with the live one, lists the files archive, then cleans up):

```bash
deploy/verify_backup.sh backups/20261129T031500Z
```

A local drill with this script on 2026-12-01 restored all 59 tables with matching counts and 59 files.

**Rehearse a full restore before launch, and every few months after.** Restore into a second, throwaway stack so the live site is untouched. In that copy, set email to a local catcher, otherwise its worker could send queued emails to real customers.

```bash
docker compose -p restore-drill -f compose.prod.yml --env-file .env.production up -d web
COMPOSE_PROJECT=restore-drill deploy/restore.sh backups/<timestamp> --yes
docker compose -p restore-drill -f compose.prod.yml down -v     # remove the drill copy
```

## Everyday operations

| Task | Command |
|---|---|
| Status of the containers | `docker compose -f compose.prod.yml ps` |
| Live logs | `docker compose -f compose.prod.yml logs -f web worker` |
| Health check (for an uptime monitor) | `https://mimystouchup.com/healthz/` returns `{"status": "ok"}` |
| Worker check (second uptime monitor) | `https://mimystouchup.com/healthz/worker/` returns 503 `"late"` when emails or jobs wait more than 15 minutes, i.e. the worker has stopped |
| Find a reported error | The error page shows a reference; `docker compose -f compose.prod.yml logs web worker \| grep <reference>` |
| Django shell | `docker compose -f compose.prod.yml exec web python manage.py shell` |
| Restart after changing `.env.production` | `docker compose -f compose.prod.yml --env-file .env.production up -d` |

Server errors, background jobs that fail for good and emails that can't be sent are emailed to `DJANGO_ADMIN_EMAILS`. Every log line carries the request ID. See also `SECURITY_REVIEW.md` for the launch security checklist.

The site is English only unless `BANGLA_ENABLED=true` is set; the Bangla version is built and translated, and switching it on brings back the `/bn/` pages and language switchers.

## Ferry payments and the chat assistant

- **bKash:** set `PAYMENT_ADAPTER=apps.integrations.payments.ManualBkashAdapter`, `BKASH_RECIPIENT_NUMBER` and `BKASH_RECIPIENT_NAME` once the receiving account is confirmed suitable for business payments. Until then customers see clearly marked test details, and `launch_check` blocks going live with Ferry checkout switched on.
- **Chat assistant:** off by default (`CHAT_REPLY_ADAPTER=apps.integrations.chat.DisabledChatReplyAdapter`), and every chat goes to Mimy. To use it live, the server needs a *private* route to an Ollama endpoint (`OLLAMA_URL`, e.g. over a VPN or SSH tunnel to a machine with a GPU). Never publish that endpoint on the internet. Then run `docker compose exec web python manage.py ai_evaluate`; replies can be switched on per brand only after it passes. If the model becomes unreachable, chats are simply handed to Mimy.

## Testing the production setup on a Windows PC

The same stack runs locally with Caddy's own certificate authority. The browser will warn about the certificate.

```powershell
# var/prod-test.env: like .env.production, but SITE_DOMAIN=localhost and SITE_URL=https://localhost:8443
$env:ENV_FILE="var/prod-test.env"; $env:HTTP_PORT="8080"; $env:HTTPS_PORT="8443"
docker compose -f compose.prod.yml up -d --build
```

Then open <https://localhost:8443/>. Stop it with `docker compose -f compose.prod.yml down`. Add `-v` to also delete its data.
