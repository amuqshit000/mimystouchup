# Mimy’s Touchup and Ferry | System design

## Product and routes

Mimy’s Touchup is the main brand. Build a premium, elegant bridal site with a modern minimal visual style. The home page features Ferry using the main site's styling and links to Ferry's dedicated boutique pages. Ferry uses a more colourful palette and imagery while sharing navigation, accessibility conventions and account controls. Leave logo and colour decisions open until references arrive. Use real portfolio and product photos as they become available.

| Area | Routes and purpose |
|---|---|
| Public beauty site | /, /about, /services, /services/[slug], /portfolio, /contact, /availability |
| Public Ferry storefront | /ferry, /ferry/products/[slug], /ferry/cart |
| Customer | /account, /account/enquiries, /account/orders, /account/messages, /account/invoices, /ferry/checkout |
| Staff | /admin with inbox, calendar, services, portfolio, catalogue, orders, payments, reviews, promotions, expenses and reports |

Prefix public and customer routes with /en or /bn. Keep language when navigating between brands. Translate UI, statuses, validation, emails and invoices. Store separate English and Bangla fields for published copy. Support licensed fonts with Bengali glyphs, mobile layouts, meaningful image alt text and keyboard access. Display Bangladeshi taka (BDT, ৳). Store money as integer paisa and timestamps in UTC. Interpret appointment dates and reporting periods in Asia/Dhaka.

Guests may browse the entire public site, view enquiry availability, and build a cart. Require an account before submitting an enquiry, sharing a cart through an order channel, checking out or opening private chat. Preserve the draft through sign-in. Use email and password, required contact phone, email verification and password reset. Phone verification comes later.

## System structure

Use one application and database with separate business modules. Proposed baseline for the empty project folder is Django and PostgreSQL with server-rendered templates and small JavaScript enhancements. Django provides an account and admin foundation. Build a tailored responsive dashboard for routine work. Use local PostgreSQL from the start so booking constraints and migrations behave consistently between development and deployment. Keep separate adapters for private media, email, image moderation, chat replies and payment instructions. Run a database-backed worker for moderation, notification delivery and AI replies. Begin chat with incremental polling and unread counts. No external service credentials are needed for a seeded local demo. Capture mail locally, use fake transactions, and run AI through a local inference process. For public hosting, use HTTPS, persistent storage and backups, transactional email, and a worker. Evaluate chatbot deployment separately from hosting the website.

| Module | Main records |
|---|---|
| Identity and brands | User, customer profile, role, business, contact settings |
| Beauty | Service and translation, gallery item, enquiry, service request line, artist calendar block, appointment |
| Ferry | Product and translation, option group and values, cart, order request, order item snapshot, delivery zone, shipment |
| Shared workflow | Conversation, participant, message, photo, versioned quote and line items, invoice, notification outbox, audit event |
| Ferry finance and reporting | Payment obligation, payment submission, payment allocation, expense, discount code, review |

Use foreign keys and database constraints. Each conversation has exactly one enquiry or order request and inherits its business and customer. Quotes belong to one request, have immutable sent revisions, and identify the exact revision accepted. Invoices snapshot confirmed commercial details. Order items snapshot the selected options and pricing. Keep payment attempts and allocations separate from the invoice. Audit staff changes to prices, confirmations, payments, refunds, permissions and moderation.

## Mimy’s Touchup workflow

1. Publish makeup, henna and hairstyling with public “starting from” prices. Provide studio appointments or travel to the client's venue in Mymensingh city, Nakla or Sherpur city. Calculate travel individually and add it as a quote line.
2. Public calendar shows future unblocked dates as “Available to enquire” by default. Full-day blocks show unavailable. Confirmed appointments and partial blocks affect the relevant times. Accept a preferred date and time as a request, including an alternate time if the client has one. Never expose appointment or customer details on the public calendar.
3. Collect services, event date, service start preference, ready-by time, client count, contact details, studio or travel, venue details if applicable and optional inspiration photos. Support multiple services and client counts without collecting names for every participant. Create a private conversation immediately and send acknowledgement.
4. Mimy reviews duration, location and travel. She sends a quote summary with service lines, proposed start/end, travel and total. The client can accept the current quote revision or request changes in chat. States are received, discussing, quoted, quote accepted, confirmed, completed, declined, cancelled or expired. Show “Awaiting artist confirmation” after client acceptance.
5. Mimy confirms the appointment, without a deposit. In one transaction, validate the accepted quote and check for conflicts against calendar blocks and existing bookings, including travel buffers. Use a database-enforced overlap constraint for active reservations and blocks on the artist calendar. Generate one service invoice when confirmation succeeds. Mimy is the only artist at launch. Keep an artist assignment field for later delegation.

## Ferry workflow

Launch with three or four products across sarees, kurtis and women’s outfits. Support ready stock, preorder and custom-made products, with selectable size, colour, fabric, stitching and measurement fields as applicable. Display lead time and availability notes. Admin controls listing availability manually. Variant stock counts come later. Collect garment measurements only when needed, with labelled units, and allow reference photos on custom requests.

Offer website checkout and messaging from the first Ferry commerce release. WhatsApp opens a draft with a safe cart summary. For Messenger, offer copy summary and open chat. Omit addresses, measurements and private photo links from outbound summaries. A messaging handoff creates a request reference if saved in the website. It does not create a second confirmed order. Staff can use the reference to continue the existing request.

- Standard order with known pricing and delivery fee: review cart, address, shipping, payment method and final totals. Customer places order. Generate invoice and show payment required. If availability or delivery price needs review, save a request and move it through a quote before placing the priced order.
- Custom or negotiated order: request → discussion → versioned quote → acceptance and order creation → required advance verified → production → dispatch → delivery. Quote includes confirmed specs, lead time, expiry and all charges. After acceptance, changes require an explicit revised agreement.
- Delivery fees default by area and may be overridden in the quote for volume. Save the agreed fee with the order. Provide manual carrier and tracking fields as a baseline. Evaluate a courier connector only if the preferred carrier offers a suitable integration without an extra integration fee.
- For COD, apply the owner's confirmed rule of 25%–50% of the dress price plus delivery upfront. Set percentage per applicable quote within that range. Calculate on the agreed garment subtotal after any garment discount, with the percentage and rounding recorded. Example: ৳2,000 dress with a 30% deposit and ৳120 delivery means ৳720 upfront and ৳1,400 due on delivery. For a fully prepaid bKash checkout, the full invoice can be requested upfront. A custom prepaid quote can specify a deposit and a balance due before dispatch. The remainder rule for this option is a recommended default.
- Keep commercial status, payment status and fulfilment status separate. An order can be placed and invoiced while awaiting payment. Release production, packing or dispatch only after required payment verification. For COD, record the cash balance and reconcile it separately before marking paid in full.

## Payment and invoices

For local testing, show simulated manual bKash instructions. For live use, confirm the payment account is suited to accepting business payments before enabling instructions. bKash describes its Personal Retail Account as a route for small businesses (https://www.bkash.com/en/page/personal-retail-account). Keep the recipient configurable so the website can preserve the manual workflow when the account is ready.

Customer submits transaction reference against a specific payable amount. Staff compares it against received funds and verifies or rejects it. Show unverified status until review. Enforce unique provider/reference on verified payments, lock the payment and relevant balance during verification, and make repeat verification idempotent. Permit corrections to rejected submissions. Keep an audit record. Do not collect a bKash PIN or OTP. Add automated collection as a later adapter.

Enquiry acknowledgement, quote summary and invoice are separate documents. Send the beauty quote summary on quote issue. Generate and send the beauty invoice on appointment confirmation and the Ferry invoice on priced order placement. Include brand, document and source IDs, issue date, customer, agreed lines, delivery/travel where applicable, tax fields if applicable, total, verified amount and balance due. Render a printable localized document in the account. Send an email with its secure link. Preserve the issued invoice and show subsequent payment status separately. Use an amended document for accepted revisions.

## Chat, photos and email

Show “Chat about your enquiry” or “Chat about your order” after submission. The account shows past chats. One admin inbox shows the brand name at the top of each thread, with brand filters, unread flags and human handoff status. Staff can take over and pause automatic replies. Keep optional WhatsApp, Messenger and phone links for conversations customers want to move outside the site.

Accept JPEG, PNG and WebP photos in chat, beauty enquiries and custom clothing requests. Proposed limits are 8 MB per photo and four per message or request. Decode the file, validate type and dimensions, strip metadata, re-encode and store privately with random names. Check content with a separate image classifier for adult or disallowed imagery. Reject clear failures and block visibility for uncertain images until staff review. If scanning is unavailable, hold uploads privately and let the text flow continue. Give the customer a status and a way to replace a rejected image. Garment and bridal photos should be included in moderation validation to check false positives. The app must check thread or request access before serving any approved image.

Use a local AI model behind the chat adapter. Provide approved bilingual service information, starting prices, policies, catalogue descriptions and only minimal context from the current thread. Reply in the customer's language, including Banglish when used, recommend services or products, and ask for missing details. Label automated replies. If the client asks for Mimy, the model is unsure, negotiation starts, or the local model is unavailable, acknowledge the handoff, mark the thread as needing a person and notify Mimy by email. Suspend the AI while staff owns the thread. Only staff can issue quotes, confirm dates, approve travel, change prices, apply discretionary discounts or verify payments. Live calendar and stock data are later read-only integrations. Model access is confined to composing a reply. Keep uploads and sensitive payment/contact fields out of its context.

Queue emails through an outbox persisted with the business event. Deduplicate by event and recipient. Suggested default: one unread-chat email per conversation per 30 minutes and one digest of routine changes per 30 minutes while retaining all updates in the account. Send the latest pending quote promptly, replacing superseded queued quote notices. Send invoices, booking confirmations and cancelled appointments as distinct events once each. Notify Mimy once per unresolved human handoff. Local development captures email without delivery.

## Staff permissions and operations

| Role | Access |
|---|---|
| Customer | Own enquiries, orders, quotes, invoices and private messages |
| Business manager (Mimy) | Both businesses’ content, inbox, calendar, quotes, orders, verification, promotions, reviews, expenses and reports |
| Owner | All business manager access plus role management, global settings and integration configuration |

Enforce role and ownership rules server-side on every write and private read, including media and invoices. Use secure sessions, CSRF protection, login and upload rate limits and private storage. Record business expenses per brand, linked to an order where useful. Moderate reviews before publishing. Allow eligibility, expiration and redemption limits on discount codes. Reports separate invoiced value, verified receipts, COD outstanding and expenses by brand and date. Calculate net cash separately from outstanding revenue.

## Build sequence and acceptance

| Release | Deliverable |
|---|---|
| Local foundation | Project setup, schema and seed data, responsive EN/BN public pages, Ferry landing and product pages, email/password accounts and staff roles |
| Beauty release | Enquiry calendar, request and chat, quote acceptance, artist confirmation, invoice, email and moderation |
| Ferry commerce release | Product options, both cart checkout and messaging, custom quotes, manual bKash verification, COD and manual tracking |
| AI and business tools | Validate local AI in parallel once chat exists. Enable for customers after bilingual and handoff evaluation. Add reviews, discounts, expenses and detailed reports in increments |
| Later | SMS verification, automated payments, carrier integration if suitable, stock by variant, additional artists, AI reading live availability and stock |

First public milestone can be a portfolio and enquiry release. Treat one to two weeks as a target for a small first release, subject to content and testing. Public checkout depends on final return, exchange, cancellation and deposit/refund terms and an appropriate payment account. Domain, provider choices and branding references remain open. Use approved photo assets before public release. Default to human chat if the public deployment cannot reliably reach an independently hosted local inference service. Never expose the local inference endpoint directly to customers.

Check the guest-to-sign-in flow preserves cart and enquiry drafts. Verify English and Bangla on mobile and desktop. With two customer accounts, check that neither can access the other's thread, photo, order or invoice. Confirm that simultaneous booking attempts cannot overlap and can be retried safely. Attempt to accept a superseded quote, verify the same reference twice and resend the same confirmation event. Check that only the current quote can be accepted, no payment is counted twice and only one invoice is generated. Test real COD calculations, an unverified deposit, custom quote changes, unsafe uploads, scanner outage and AI handoff. Verify production recoverability with database and media backups.

## Handoff prompt for Claude Code

> Read SYSTEM_DESIGN.md as the project specification. Inspect the project folder and report the starting state. Implement the Local Foundation milestone first using Django and PostgreSQL unless there is a concrete reason to propose a change. Set up reproducible Windows-friendly local instructions, environment variable examples without secrets, migrations, fictional seed data and separate English and Bangla routes. Add a responsive Mimy’s Touchup homepage with a Ferry feature that follows the main design and separate Ferry catalogue pages with their own theme. Implement customer sign-in and role enforcement. Provide a local mail capture path and keep payment, moderation and AI configurable. Verify the milestone through public browsing, account registration and role checks. Document the commands to run it and any issues found. Stop after the milestone so we can review it before building the beauty workflow. Treat future phases as specifications, not permission to activate live integrations.
