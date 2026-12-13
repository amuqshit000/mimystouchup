# Mimy's Touchup & Ferry

Bilingual (English / বাংলা) website for **Mimy's Touchup**, a bridal makeup, henna and hairstyling service in Mymensingh, Nakla and Sherpur, and **Ferry**, her boutique for sarees, kurtis and women's outfits.

- Specification: [`SYSTEM_DESIGN.md`](SYSTEM_DESIGN.md) · [`SYSTEM_DESIGN_DIAGRAMS.md`](SYSTEM_DESIGN_DIAGRAMS.md)
- Technology choices: [`TECH_STACK.md`](TECH_STACK.md)
- Status: **All 12 phases built**: foundation, workflow engine, beauty enquiries, private chat with photos, quotes → booking → invoices, launch readiness, the Ferry cart and messaging, website checkout and custom orders, payments and delivery, a local AI chat assistant (10), business tools: moderated reviews, discount codes, expenses, beauty payment records and money reports (11), and hardening and handover: acceptance tests ([`ACCEPTANCE.md`](ACCEPTANCE.md)), a security review ([`SECURITY_REVIEW.md`](SECURITY_REVIEW.md)), error alerts with request IDs, worker monitoring, a backup check script and a staff guide at `/admin/help/` (12). The site is **English only for now**; the Bangla version is built and comes back with `BANGLA_ENABLED=true`. Going live waits on the real content, domain, server, email provider and bKash account; see [`CONTENT_AND_DECISIONS.md`](CONTENT_AND_DECISIONS.md) and [`deploy/README.md`](deploy/README.md).

## What's built so far

| Area | Routes |
|---|---|
| Public beauty site | `/en/` `/en/about/` `/en/services/` `/en/services/<slug>/` `/en/portfolio/` `/en/contact/` `/en/availability/` |
| Beauty enquiry | `/en/enquire/`: guests can fill it in, then sign in to send. Their draft is kept through sign-in. Open calendar dates link here |
| Ferry boutique (own colourful theme) | `/en/ferry/` `/en/ferry/products/<slug>/` (choose options, add to cart) `/en/ferry/cart/` (quantities, delivery area, totals; send on WhatsApp or Messenger) `/en/ferry/requests/<FR ref>/share/` `/en/ferry/policies/` |
| Ferry checkout and custom orders | `/en/ferry/checkout/` → `…/checkout/review/` (address, bKash or cash on delivery with the advance worked out, place order → invoice). `/en/ferry/cart/quote/` (made-to-measure: private measurements and reference photos → Mimy sends a quote → accepting with an address places the order) |
| Customer account | `/en/account/`, `…/enquiries/`, `…/requests/<ref>/` (details, quote to accept or ask changes, booking, history, cancel), `…/messages/` (private chats with unread counts), `…/orders/` (Ferry requests and orders: status, what to pay, bKash instructions and "I've paid" with the transaction ID, tracking), `…/invoices/` and `…/invoices/<ref>/` (printable) |
| Sign-in | `/en/auth/login/` `/en/auth/signup/`, plus email verification and password reset |
| Staff dashboard | `/admin/inbox/` (both brands, filters, unread, needs a person, search by reference/name/email/phone), `/admin/requests/<ref>/` (chat, take over, decline, quote, confirm, complete, cancel booking), `/admin/requests/<ref>/quote/` (send or revise a quote), `/admin/calendar/` (month grid / phone agenda, add and remove blocks), `/admin/invoices/`, `/admin/orders/` (Ferry orders, filters, search), `/admin/payments/` (check bKash IDs, reconcile cash on delivery), `/admin/assistant/` (local AI status, try a message, bilingual evaluation, recent decisions), `/admin/moderation/` (photo review), `/admin/reviews/` (publish or decline reviews), `/admin/promotions/` (discount codes), `/admin/expenses/` (per brand and month, CSV), `/admin/reports/` (invoiced, received, outstanding, expenses, net cash; CSV), `/admin/invoices/<ref>/` (record beauty payments), `/admin/help/` (staff guide), `/admin/roles/` (owner only) |
| System admin | `/system-admin/`: Django admin for content editing (manager and owner). Users, jobs, emails and audit log are owner only |
| Private photos | `/private/photos/<uuid>/`: served only to the request's customer (once approved) or staff |
| Search engines and monitoring | `/sitemap.xml` (both languages with hreflang), `/robots.txt`, `/healthz/` |

Every public and customer page also exists under `/bn/…`, and the language switch keeps you on the same page.

## Run it locally (Windows)

Requirements: **Python 3.13+**, **uv**, **Docker Desktop** (for PostgreSQL 17 and Mailpit) and Git. Node.js and GNU gettext are *not* needed.

```powershell
# 1. Install uv once (if `uv --version` fails)
python -m pip install --user uv

# 2. Configure: copy the example env file, then set DJANGO_SECRET_KEY,
#    POSTGRES_PASSWORD (also in DATABASE_URL) and DEMO_PASSWORD
Copy-Item .env.example .env

# 3. Start PostgreSQL 17 and Mailpit in Docker
docker compose up -d

# 4. Install dependencies, set up the database, CSS and translations
uv sync
uv run manage.py migrate
uv run manage.py tailwind build
uv run manage.py i18n_sync
uv run manage.py seed_demo
uv run manage.py demo_photos     # optional: realistic free demo photos (assets/demo/CREDITS.md)

# 5. Run the site
uv run manage.py runserver

# 6. In a second terminal: the background worker (sends emails, checks photos)
uv run manage.py run_worker
```

Without the worker, enquiries and chats still work, but emails stay queued, uploaded photos stay "being checked", overdue quotes aren't marked expired (accepting one still fails once its deadline passes) and the chat assistant doesn't reply.

### Optional: the local AI chat assistant

Automatic chat replies are off until you switch them on. To try them on this computer (uses the NVIDIA GPU if Docker can see it, otherwise the CPU):

```powershell
docker compose --profile ai up -d ollama
docker compose exec ollama ollama pull gemma3:4b
```

Set `CHAT_REPLY_ADAPTER=apps.integrations.chat.OllamaChatReplyAdapter` and `OLLAMA_MODEL=gemma3:4b` in `.env`, restart the site and worker, then open **Dashboard → Assistant** to try messages and run the evaluation (or `uv run manage.py ai_evaluate`). Once the model passes, the owner can switch replies on per brand in System admin → Businesses. The model only ever sees approved public facts and the last few chat messages with phone numbers, emails, links and transaction IDs removed; it can't book, confirm, change prices or check payments.

Then open:

- Website: <http://127.0.0.1:8000/> (redirects to `/en/`)
- Captured emails (verification, password reset): <http://localhost:8025/>
- Staff dashboard: <http://127.0.0.1:8000/admin/>

### Demo accounts

`seed_demo` creates four fictional accounts. They all use the `DEMO_PASSWORD` from your `.env`.

| Email | Role |
|---|---|
| `owner@mimystouchup.test` | Owner |
| `mimy@mimystouchup.test` | Business manager (Mimy) |
| `customer.one@example.test` | Customer |
| `customer.two@example.test` | Customer |

To create a real owner account instead, run `uv run manage.py createsuperuser`. This always creates the **Owner** role.

### Everyday commands

| Task | Command |
|---|---|
| Dev server with live CSS rebuild | `uv run manage.py tailwind runserver` |
| Run tests | `uv run pytest` |
| Process queued emails and jobs once | `uv run manage.py run_worker --once` |
| Lint | `uv run ruff check .` and `uv run djlint templates --lint` |
| Update translations after changing text | `uv run manage.py i18n_sync`, then fill new entries in `locale/bn/LC_MESSAGES/django.po` |
| Check every string is translated | `uv run manage.py i18n_sync --check` |
| New migrations after model changes | `uv run manage.py makemigrations` |
| Stop the database | `docker compose down` (data is kept in a Docker volume) |
| Re-download web fonts | `uv run python scripts/fetch_fonts.py` |
| What still blocks the launch | `uv run manage.py launch_check` |
| Rebuild resized copies of public images | `uv run manage.py build_image_variants` |
| Set up a fresh real database (no demo data) | `uv run manage.py setup_site` |

## Design

Two brands, one system (`assets/css/source.css`, each brand in its own `[data-brand]` block):

- **Mimy's Touchup** ("Rose-cocoa"): a deep, warm rose-brown base across the whole site, with even deeper bands (home hero, footer, photo cards), blush buttons and champagne stars. Headings are **Libre Caslon Text**, reading text is **EB Garamond** (drawn 12% larger via `size-adjust`, as its letters are small). The home page opens with a "wedding week" (holud, mehedi, biye, bou-bhat) and an "In the details" zoom story.
- **Ferry** sits on the same rose-cocoa base with its own saffron and terracotta, **Fraunces** headings and **Jost** text, plus a floating dock on phones.
- Fonts are self-hosted (`scripts/fetch_fonts.py`, SIL OFL). A tiny ৳-only font draws prices, so English pages never download the Bengali fonts; those are listed only for Bengali pages.
- **Motion** (`static/js/motion.js`, `static/js/site.js`): 3D coverflow carousels, a pinned hero, photo morphs between pages (View Transitions), fabric zoom, fly-to-cart, stacking steps, before/after sliders, and smooth wheel scrolling (Lenis, self-hosted in `static/vendor/lenis`). Everything works without JavaScript, and motion is off for people who ask for reduced motion.
- The demo photos are free Unsplash images, **not** Mimy's work. Replace them before launch.

## How it's organised

```text
config/            settings (base / dev / test / prod), URLs
apps/core/         brands (Business), money & translation helpers, seed_demo, i18n_sync
apps/accounts/     email-login User with roles (customer / manager / owner), profile, account pages
apps/audit/        append-only audit events (role changes now; prices, payments etc. later)
apps/billing/      versioned quotes, acceptances, invoices (immutable snapshots), quote expiry job
apps/workflow/     requests (state machine, references, idempotent creation), threads, messages,
                   read state, private photos (sanitise + moderate), guest drafts, chat views
apps/jobs/         database job queue + `run_worker` (SKIP LOCKED leases, retries, backoff)
apps/notifications/ email outbox (dedupe per event+recipient, coalescing, skip-if-read, bilingual)
apps/beauty/       services, portfolio, travel areas, artist, reservations, availability, enquiries,
                   appointments and booking commands (confirm / complete / cancel, calendar blocks)
apps/ferry/        products, images, options (size/colour/fabric/stitching), measurement fields
apps/dashboard/    staff dashboard at /admin
apps/integrations/ swappable payment (simulated bKash), moderation (hold for review), chat-reply (off)
templates/         all pages; allauth sign-in pages restyled under templates/allauth/
assets/css/        Tailwind source with both brand themes (placeholder colours and fonts)
locale/bn/         Bangla translations
```

Key rules already enforced:

- **No double booking.** Appointments and calendar blocks share one table with a PostgreSQL exclusion constraint (same artist plus overlapping half-open time range). The public calendar shows only a status per date, never times or names.
- **Money** is stored as integer paisa and shown as `৳2,000` (`৳২,০০০` in Bangla) with lakh grouping.
- **Time** is stored in UTC and shown in Asia/Dhaka.
- **Roles are checked on the server** for every staff view. Public sign-up always creates customers, owners can't change their own role, and role changes are audited.
- **Security headers:** Content Security Policy (no inline scripts), X-Frame-Options DENY, CSRF, Argon2 passwords, and allauth rate limits on login, sign-up and password reset.
- **Requests can't be duplicated.** Each form carries a submission key, so double clicks and retries create one enquiry, one thread and one set of emails. Status changes lock the row and follow the spec's state machine.
- **Chats are private.** Every chat, poll, request and photo URL is checked against the owner, and unknown and forbidden both return 404. Chat emails never contain message text, are sent at most once per 30 minutes per conversation, and are skipped if the message was already read.
- **Photos are sanitised.** Only real JPEG, PNG and WebP images are accepted (8 MB, 4 at a time). Each one is fully decoded, rotated upright, stripped of all metadata, re-encoded and stored privately under a random name. It stays hidden until moderation approves it, and if the scanner is down it is held for staff.
- **Quotes are versioned and immutable.** Each revision is a new record; the database allows only one live (sent or accepted) revision per request. Customers can accept only the current, unexpired revision; older, withdrawn or expired ones are refused, and accepting twice changes nothing. A new revision replaces any older quote email still waiting to be sent.
- **Confirmation is one transaction.** Mimy's confirmation re-checks the accepted revision, reserves the service time plus travel buffers on the calendar (the exclusion constraint rejects overlaps, including two simultaneous confirmations), creates the appointment and exactly one invoice, and queues the booking and invoice emails once each. Any conflict rolls everything back so it can be retried with a new time.
- **Invoices are snapshots.** Business, customer, location, lines and totals are copied when issued and never edited; cancelling a booking frees the calendar and marks the invoice cancelled. Paid and balance due are shown separately (payment recording arrives with the payments phase).
- **Carts are safe to share.** A cart works for guests and is merged into the account at sign-in. Prices are always recalculated from the catalogue; items or options that are no longer available are flagged and left out of the total. Sending a cart on WhatsApp or Messenger needs an account and saves an FR request with a frozen snapshot (sending the same cart again reuses it). The shared text contains only items, options, prices, the delivery area and the reference: never a name, phone, email, address, measurements or photo links.
- **Public photos are cleaned.** Every image staff upload (services, portfolio, products, portrait, logo) is turned upright, stripped of GPS location and camera data, capped at 2400 px and given 480/960/1600 px WebP copies; pages list them in `srcset` so phones download a fraction of the size.
- **Accessible by test.** An automated audit loads every public, customer and staff page in both languages and checks headings, alt text, form labels, link and button names, ids and ARIA references, plus WCAG AA contrast for both brand palettes.
- **Production-ready packaging.** `compose.prod.yml` runs Caddy (automatic HTTPS), Gunicorn, the worker and PostgreSQL; `manage.py check --deploy` is clean; `deploy/backup.sh` and `deploy/restore.sh` were tested end to end (restore into a fresh stack matched exactly).
- **No live integrations.** Payments, moderation and AI default to simulated or disabled adapters, and mail is captured by Mailpit.

## Going live

See [`deploy/README.md`](deploy/README.md) for the server setup, updates, backups and restore drills. `manage.py launch_check` lists anything that still blocks the launch.

## Placeholders to replace before going public

- Brand colours and fonts: the `[data-brand]` blocks in `assets/css/source.css`
- Photos: seed images are generated gradients. Upload approved photos in `/system-admin/`
- Prices, service copy and photos (`/system-admin/` → Services)
- Contact phone, WhatsApp and Messenger links, studio address, map link, hours, About text, portrait, logo and search description (`/system-admin/` → Businesses; editable by Mimy)
- The favicon (`static/img/favicon.svg`) once the logo exists
