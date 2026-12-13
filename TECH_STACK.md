# Mimy's Touchup & Ferry: Technology Stack

> Companion to [`SYSTEM_DESIGN.md`](SYSTEM_DESIGN.md) and [`SYSTEM_DESIGN_DIAGRAMS.md`](SYSTEM_DESIGN_DIAGRAMS.md).
> Status: **proposed** for the Local Foundation milestone (November 2026). Exact patch versions are pinned in `uv.lock` when the project is set up.

## At a glance

| Layer | Choice | Why |
|---|---|---|
| Language | **Python 3.14** | Already installed on the development PC, and supported by everything below |
| Web framework | **Django 5.2 LTS** | Accounts, admin, translations, forms and security are built in. Supported until April 2028 |
| Database | **PostgreSQL 17** | Range types and exclusion constraints stop double bookings at the database level |
| Pages | **Django templates + HTMX 2** | Fast, server-rendered pages. HTMX adds chat polling and cart updates without a JavaScript framework |
| Styling | **Tailwind CSS 4** (standalone CLI) | Quick to build responsive layouts, with two brand themes from shared design tokens. No Node.js needed |
| Accounts | **django-allauth** | Email login, email verification, password reset and login rate limits |
| Background jobs | **PostgreSQL job + outbox tables** with a Django worker command | Emails and jobs are saved in the same transaction as the business change. No Redis needed |
| Email | **Mailpit** (local) and **django-anymail** (live) | Local mail is captured and never delivered. Live provider can be swapped later |
| Images | **Pillow** + private storage | Decode, check, strip metadata and re-encode every upload |
| Local AI | **Ollama** behind a chat adapter | Runs a model on our own machine. Never exposed to customers |
| Payments | **Manual bKash adapter** (simulated locally) | Matches the manual verification workflow. No bKash API in phase 1 |
| Testing | **pytest, pytest-django, factory-boy, Playwright** | Unit, concurrency and real-browser tests in English and Bangla |
| Code quality | **Ruff, djLint, pre-commit, GitHub Actions** | Consistent code and automatic checks on every push |
| Hosting (proposed) | **Linux VPS + Docker Compose + Caddy** | HTTPS, persistent storage, worker and backups in one place. Provider still open |

## 1. Language, framework and tooling

| Tool | Purpose |
|---|---|
| Python 3.14 | Application language |
| Django 5.2 LTS | Web framework. Upgrade path to the next LTS (6.2) when it ships |
| uv | Creates the virtual environment, installs packages and locks versions (`pyproject.toml` + `uv.lock`). Works well on Windows |
| django-environ | Reads settings from environment variables. `.env.example` documents every variable with no secrets |
| Settings split | `settings/base.py`, `settings/dev.py`, `settings/prod.py` |

## 2. Database

| Tool | Purpose |
|---|---|
| PostgreSQL 17 | One database for both businesses, used in development and production from day one |
| psycopg 3 | PostgreSQL driver for Django |
| `django.contrib.postgres` | `DateTimeRangeField` and `ExclusionConstraint` for the artist reservation table |
| `btree_gist` extension | Lets one exclusion constraint combine "same artist" with "overlapping time range" |
| Row locks (`select_for_update`) | Locks quotes, balances and payments during accept, confirm and verify commands |

Key rules enforced in the database:

- Appointments and calendar blocks share one reservation table. Half-open time ranges (`[start, end)`) mean back-to-back bookings can touch but never overlap.
- Verified payments have a unique provider and reference, so the same payment can never be counted twice.
- Money is stored as integer **paisa** (`BigIntegerField`). Floats are never used for money.
- All timestamps are stored in UTC. Dates and reports are shown in `Asia/Dhaka`.

## 3. Pages, styling and front end

| Tool | Purpose |
|---|---|
| Django templates | All pages are rendered on the server, which is good for speed, SEO and accessibility |
| HTMX 2 (self-hosted file) | Partial page updates: chat polling and unread counts, cart changes, availability calendar navigation |
| Small vanilla JavaScript | Image previews, copy-to-clipboard for Messenger summaries, and other minor touches |
| Tailwind CSS 4 via `django-tailwind-cli` | Utility CSS built by the standalone Tailwind binary. No Node.js or npm required |
| CSS custom properties | Two themes share one layout: `data-brand="touchup"` (elegant, minimal) and `data-brand="ferry"` (colourful) |
| WhiteNoise | Serves compressed, cache-busted static files |
| Self-hosted fonts | Placeholders until branding arrives: **Noto Serif Bengali** and **Noto Sans Bengali** (Bangla), plus a Latin display serif such as **Cormorant Garamond**. All are under the SIL Open Font License |

Accessibility: semantic HTML, keyboard-reachable controls, visible focus states, meaningful `alt` text on every image, and mobile-first layouts.

## 4. English and Bangla

| Tool | Purpose |
|---|---|
| Django i18n + `i18n_patterns` | `/en/...` and `/bn/...` URL prefixes. The language is kept when moving between Mimy's Touchup and Ferry |
| `.po` / `.mo` files via `manage.py i18n_sync` | Translations for UI text, statuses, validation messages, emails and invoices. The project's own command uses **Babel** (pure Python) with Django's template extractor, so GNU gettext isn't needed on Windows. It also covers allauth's sign-in pages and emails, which ship without Bangla |
| Explicit `_en` / `_bn` model fields | Published content such as services, products and portfolio captions has separate English and Bangla fields, as the spec requires |
| Custom template filters | Formats BDT money (`৳2,000`) and optional Bangla digits (`৳২,০০০`) |

## 5. Money and time

| Item | Decision |
|---|---|
| Currency | BDT only, shown with `৳` |
| Storage | Integer paisa (`৳1 = 100 paisa`), with a small `Money` helper for arithmetic and rounding |
| Deposits | The COD advance percentage (25–50%) and rounding rule are saved on each quote or order |
| Time zone | `USE_TZ = True`, stored in UTC, `TIME_ZONE = "Asia/Dhaka"` |
| `tzdata` package | Needed on Windows, which has no built-in IANA time zone database |

## 6. Accounts, roles and security

| Tool | Purpose |
|---|---|
| Custom `User` model | Email is the login, with a required contact phone |
| django-allauth | Sign-up, email verification, password reset and login rate limits |
| django-phonenumber-field + `phonenumbers` | Validates Bangladeshi phone numbers. SMS verification comes later |
| argon2-cffi | Argon2 password hashing |
| Roles | `customer`, `manager` (Mimy) and `owner`, backed by Django groups and checked in views and query sets |
| Ownership checks | Every private read and write (threads, photos, orders, invoices) is filtered by owner or staff role on the server |
| django-csp | Content Security Policy headers |
| django-ratelimit | Upload and form rate limits |
| Django built-ins | CSRF protection, secure session cookies, clickjacking protection, HSTS in production |

Route note: the spec reserves `/admin` for the custom staff dashboard. Django's built-in admin moves to `/system-admin/`. Until the dashboard's own editing screens exist, the manager can edit content there too. Users, roles, business settings and the audit log stay owner only.

## 7. Photos and private media

| Tool | Purpose |
|---|---|
| Pillow | Fully decodes each upload, checks type (JPEG/PNG/WebP), size (8 MB) and dimensions, strips EXIF/GPS metadata and re-encodes it |
| Private storage | Files are saved with random UUID names outside the public static/media folders |
| Protected file view | Every image request checks thread or request access before the file is sent. In production, Caddy streams the file after Django approves it |
| `django-storages` (later) | Optional S3-compatible object storage for production media |
| Moderation adapter | Local dev: a fake classifier, plus a "hold for review" mode. Candidate real classifier: an open image-safety model run with **ONNX Runtime**, tested against bridal and garment photos for false positives |

## 8. Background worker, outbox and notifications

| Component | Purpose |
|---|---|
| `Job` and `Outbox` tables | Written in the same database transaction as the business event, such as a quote being sent or a booking being confirmed |
| `manage.py run_worker` | Claims jobs with `SELECT ... FOR UPDATE SKIP LOCKED` and a time-limited lease, with retry limits and backoff |
| Deduplication | Unique keys per event and recipient, so a confirmation or invoice email goes out only once |
| Coalescing | One unread-chat email per conversation per 30 minutes, and one digest of routine changes per 30 minutes |

Why not Celery and Redis: they add another service to install and run on Windows and on the server. The spec asks for a database-backed worker so that email jobs share the business transaction.

## 9. Email

| Environment | Tool |
|---|---|
| Local | **Mailpit** in Docker captures all mail. View it at `http://localhost:8025` |
| Tests | Django's in-memory email backend |
| Live | **django-anymail** with a transactional provider, to be chosen later (for example Amazon SES, Postmark or Brevo) |

Emails are bilingual Django templates that contain secure account links, never attachments with private data.

## 10. Chat

| Phase | Approach |
|---|---|
| First release | HTMX polling every few seconds while a thread is open, plus unread counts in the header |
| Later, if needed | WebSockets via Django Channels. Not needed at launch |

External links: WhatsApp (`wa.me` with a safe pre-filled summary), Messenger (copy summary and open chat) and a phone link.

## 11. Local AI assistant

| Item | Decision |
|---|---|
| Runtime | **Ollama** on the local machine, reached only by the worker over HTTP |
| Candidate models | Small multilingual open models such as **Qwen 3** or **Gemma 3**, evaluated for Bangla and Banglish before customers see them |
| Adapter | `ChatReplyAdapter` interface, with a fake adapter for tests and an `ollama` adapter for real use |
| Safety | The model gets approved facts plus redacted recent text only. It has no uploads, payment references, contact fields or write actions. A conversation revision check suppresses late replies after staff take over |
| Fallback | If the model is unavailable or unsure, the thread is handed to a person and Mimy gets an email |

## 12. Payments

| Item | Decision |
|---|---|
| Local | Simulated manual bKash instructions with fake transactions |
| Live (later) | Manual bKash instructions with a configurable recipient account. Staff verify each transaction reference |
| Never collected | bKash PIN or OTP |
| Later | An automated payment adapter, if a suitable account and API become available |

## 13. Quotes and invoices

| Item | Decision |
|---|---|
| Format | Localized HTML documents with a print stylesheet, viewable in the customer account |
| PDF export (later) | **WeasyPrint** on the Linux server, which shapes Bengali text correctly. It is awkward to install on Windows, so it is not part of local setup |
| Integrity | Issued invoices are immutable snapshots. Changes create an amended document |

## 14. Testing and code quality

| Tool | Purpose |
|---|---|
| pytest + pytest-django | Test runner against a real PostgreSQL test database |
| factory-boy | Builds fictional test customers, services, products and orders |
| Concurrency tests | Parallel threads try to double-book, double-verify and re-send events, to prove the constraints hold |
| Playwright for Python | Browser checks in English and Bangla, on mobile and desktop sizes |
| coverage.py | Test coverage reports |
| Ruff | Python linting and formatting |
| djLint | Template linting and formatting |
| pre-commit | Runs Ruff and djLint before each commit |
| GitHub Actions | CI with a PostgreSQL service container on every push and pull request |

## 15. Hosting and operations (proposed, still open)

| Piece | Proposal |
|---|---|
| Server | A small Linux VPS. Provider still open |
| Packaging | Docker Compose with `web` (Gunicorn), `worker`, `postgres` and `caddy` |
| HTTPS | Caddy with automatic Let's Encrypt certificates |
| Backups | Nightly `pg_dump` and private media copied off-site with **restic**, with a restore test before launch |
| Monitoring | Django error emails at first, with Sentry as an optional later addition |
| AI in production | Hosted separately from the website. Human-only chat is the default if it can't be reached reliably |

## 16. Planned Django apps (modules)

| App | Owns |
|---|---|
| `core` | Businesses (Touchup, Ferry), contact settings, shared utilities, money and time helpers |
| `accounts` | User, customer profile, roles |
| `beauty` | Services and translations, portfolio, enquiries, reservations and calendar blocks, appointments |
| `ferry` | Products, options, cart, order requests, order items, delivery zones, shipments |
| `conversations` | Threads, participants, messages, photos and moderation |
| `documents` | Quote revisions, acceptances, invoices and amendments |
| `payments` | Obligations, submissions, allocations, reconciliation |
| `notifications` | Outbox, email templates, delivery log |
| `jobs` | Job table and worker command |
| `dashboard` | Custom staff screens at `/admin` |
| `audit` | Audit events for staff changes |

## 17. Windows development setup

Required:

1. **Python 3.14**: already installed
2. **uv**: `python -m pip install --user uv`
3. **Docker Desktop** (needs WSL 2): runs **PostgreSQL 17.7** and **Mailpit**, with versions pinned in `docker-compose.yml`
4. **Git**: already installed

Optional:

- **Ollama**: only needed when testing the AI assistant

Node.js is **not** required.

## 18. Python packages (initial)

```text
# runtime
django>=5.2,<5.3
psycopg[binary]
django-environ
django-allauth
django-phonenumber-field
phonenumbers
argon2-cffi
django-csp
django-ratelimit
django-tailwind-cli
django-htmx       # htmx 2 script + request helpers
whitenoise
pillow
tzdata
django-anymail
gunicorn          # production only (Linux)

# development and tests
pytest
pytest-django
factory-boy
coverage
playwright        # added with the beauty release's browser tests
pytest-playwright
babel             # pure-Python translation extraction and compiling (manage.py i18n_sync)
ruff
djlint
pre-commit
```

## 19. Deliberately not chosen

| Option | Reason |
|---|---|
| React / Next.js single-page app | Adds a second codebase and build step. Server-rendered pages + HTMX cover the needs |
| Celery + Redis | Another service to run. The outbox must share the database transaction anyway |
| SQLite in development | No exclusion constraints or range types, so booking rules would behave differently from production |
| Shopify / WordPress | Can't model the quote, booking, deposit and verification workflows in the spec |
| Firebase / hosted BaaS | Weaker relational constraints, plus vendor lock-in |
| Hosted AI APIs | The spec asks for a local model, with customer data kept out of third-party services |

## 20. Open decisions

- Logo, colours and final licensed fonts with Bengali glyphs
- Domain and hosting provider
- Transactional email provider
- Image classifier model, after the false-positive test on bridal and garment photos
- AI model choice, after the Bangla and Banglish evaluation
- Business bKash account suitability
- Courier and tracking integration
- Return, exchange, cancellation and refund terms (these block public checkout)
