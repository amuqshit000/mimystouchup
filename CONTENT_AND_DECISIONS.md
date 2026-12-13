# What we need from you and Mimy

Everything the site still needs before it can go public. Tick items off as we settle them.
The **Needed by** column shows which phase each item is needed for.
"Now" means the site already uses a placeholder for it.

**All 12 phases are built (2026-12-01) and the site is English only for now.** Every item below can be sent gradually; the site works with placeholders until then. Bangla copy (the "BN" parts) is only needed if you switch the Bangla version back on.

## 1. Files and photos to send

Send the original files, not screenshots or images forwarded through WhatsApp, because WhatsApp shrinks them.
Mimy should approve every photo of a person before it goes on the site.

| # | Item | Details | Needed by |
|---|---|---|---|
| 1.1 | Logo | Any format. A vector file (SVG/AI/PDF) is ideal. Also a square version for the browser tab icon | Phase 6 |
| 1.2 | Mimy's portrait | For the About page. Portrait orientation, good light | Phase 6 |
| 1.3 | Portfolio photos | 12–30 of her best looks, labelled makeup / henna / hair. Brides must have agreed to their photos being shown | Phase 6 |
| 1.4 | One photo per service | For the service pages (8 services, see section 3) | Phase 6 |
| 1.5 | Studio photos (optional) | Inside or outside the studio, for Contact or About | Phase 6 |
| 1.6 | Ferry product photos | 3–4 launch products, 2–4 photos each (front, detail, worn if possible) | Phase 7 |
| 1.7 | Ferry banner photo | One colourful image for the Ferry landing page | Phase 7 |
| 1.8 | Colour and style references | Screenshots of websites or Instagram pages Mimy likes, and any brand colours she already uses | Phase 6 |
| 1.9 | Fonts | Only if she uses a specific paid font. The current fonts are free Google fonts with Bangla support | Phase 6 |
| 1.10 | Before and after pairs (optional, very persuasive) | The same bride before and after makeup, same pose and light, with her consent. Upload the "before" in the admin on that portfolio item (field "before photo"); the Portfolio page then shows a slider. Nothing shows until real pairs are added | Any time |
| 1.11 | One close-up for the home page "In the details" story | A sharp, front-facing bridal close-up (eyes and lips clearly visible). It currently uses a demo photo; when replaced, its zoom points (`DETAIL_STORY_POINTS` in `apps/core/views.py`) need adjusting to the new face | Any time |

## 2. Names and wording

| # | Question | Current placeholder | Needed by |
|---|---|---|---|
| 2.1 | Brand name in Bangla: is "মিমি'স টাচআপ" right? | মিমি'স টাচআপ | Now |
| 2.2 | Ferry in Bangla: "ফেরি", or keep "Ferry" everywhere? | ফেরি | Now |
| 2.3 | Tagline for Mimy's Touchup (EN + BN) | "Bridal makeup, henna and hairstyling" | Phase 6 |
| 2.4 | Tagline for Ferry (EN + BN) | "Sarees, kurtis and women's outfits" | Phase 7 |
| 2.5 | About Mimy: a short bio (experience, training, style) | Placeholder text | Phase 6 |
| 2.6 | How she wants to be named on the site and in emails: "Mimy", her full name, or something else? | "Mimy" / "মিমি" | Now |
| 2.7 | A description and "what's included" for each service (see 3) | Placeholder text | Phase 6 |

## 3. Services, prices and timings

Please confirm or correct each row. Prices are the public "starting from" price per person.
The time is how long one person usually takes, which Mimy uses when planning a quote.

| Service | Starting price (now) | Time per person (now) | Can she travel for it? (now) |
|---|---|---|---|
| Bridal makeup | ৳12,000 | 150 min | Yes |
| Reception makeup | ৳9,000 | 120 min | Yes |
| Holud makeup | ৳6,000 | 90 min | Yes |
| Party and guest makeup | ৳3,000 | 60 min | Yes |
| Bridal henna | ৳4,000 | 180 min | Yes |
| Guest henna | ৳800 | 30 min | Yes |
| Bridal hairstyling | ৳3,500 | 60 min | Yes |
| Party hairstyle | ৳1,500 | 40 min | Studio only |

- [ ] 3.1 Any services to add or remove? For example, packages, trials, saree draping or nails.
- [ ] 3.2 Travel areas are Mymensingh city, Nakla and Sherpur city. Are these all of them?
- [ ] 3.3 Is there a usual travel charge per area, as a guide for Mimy's quotes? Customers never see it as a fixed price.

## 4. Contact and business details

| # | Item | Current placeholder | Needed by |
|---|---|---|---|
| 4.1 | Studio address (EN + BN) and a Google Maps link | "Studio address to be confirmed, Mymensingh" | Phase 6 |
| 4.2 | Public phone number | none | Phase 6 |
| 4.3 | WhatsApp number | none | Phase 6 |
| 4.4 | Facebook page and Messenger link | none | Phase 6 |
| 4.5 | Instagram profile | none | Phase 6 |
| 4.6 | Public email address(es), one for each brand or one shared | hello@… / ferry@… (fake) | Phase 6 |
| 4.7 | Which email address should get Mimy's staff alerts (new enquiry, quote accepted, photos to review)? | demo account | Phase 6 |
| 4.8 | The owner account: your email address, so you can manage roles and settings | demo account | Phase 6 |
| 4.9 | Studio opening hours or usual working hours, if any | none | Phase 6 |

## 5. Beauty booking policies (from Phase 5)

| # | Question | Current behaviour | Needed by |
|---|---|---|---|
| 5.1 | How do brides pay: cash on the day, bKash, or part in advance? This wording goes on the invoice | Invoice says "No deposit was required" and shows the full balance due | Phase 6 |
| 5.2 | Cancellation policy: what happens if a bride cancels after Mimy confirms? Is there any fee? | Mimy can cancel in the dashboard; no fee rules | Phase 6 |
| 5.3 | How long should a quote stay valid by default? | 7 days, never later than the event | Now |
| 5.4 | Default travel time to block before and after a venue booking | 60 min each way | Now |
| 5.5 | Does the business need VAT or tax shown on invoices? Is there a trade licence or BIN to print? | No tax lines | Phase 6 |
| 5.6 | How far ahead can people book? | 1 year | Now |
| 5.7 | Should anything else appear on the invoice? For example a thank-you note, terms, or a licence number | none | Phase 6 |

## 6. Ferry: products and policies

| # | Question | Needed by |
|---|---|---|
| 6.1 | The 3–4 launch products. For each: name (EN + BN), category (saree / kurti / outfit), price, fabric, colours, sizes, and whether it is ready stock, preorder or made to measure | Phase 7 |
| 6.2 | Lead time for preorder and made-to-measure items | Phase 7 |
| 6.3 | Which measurements to ask for made-to-measure orders, and in inches or cm. The form is built (per product, in System admin → Products → measurement fields); the demo lehenga asks bust, waist, hip and length in inches | Phase 8 (built, needs your list) |
| 6.4 | Delivery fee for each area. The demo uses placeholders: Mymensingh city ৳60, Mymensingh division ৳100, Dhaka ৳120, rest of Bangladesh ৳150. Are the areas and fees right? Mimy can edit them in System admin → Delivery areas | Phase 7 (cart already uses them) |
| 6.4b | The Ferry WhatsApp number and Messenger link, used by the "Send on WhatsApp / Messenger" buttons | Phase 7 |
| 6.5 | Courier service used, if there is a usual one. Staff type the courier and tracking number when dispatching; a courier connection can come later | Phase 9 (built) |
| 6.6 | Cash-on-delivery advance: the agreed range is 25–50% of the dress price plus delivery. **The demo uses 30%** (System admin → Businesses → Ferry → Ferry shop). Mimy can set another % per custom quote | Phase 9 (built, confirm the default) |
| 6.7 | Return, exchange and refund policy, in English and Bangla. **Required before checkout is switched on**: `launch_check` blocks it while the policy is missing or still the "[demo]" text | Phase 8 (built, needs your wording) |
| 6.8 | Cancellation rules for custom orders once production has started (goes in the same policy text) | Phase 8 |
| 6.9 | Should website checkout be on at launch? It's a switch (System admin → Businesses → Ferry). With it off, customers can still send their cart on WhatsApp/Messenger or ask for a quote | Phase 8 |

## 7. Payments

| # | Question | Needed by |
|---|---|---|
| 7.1 | The bKash number that will receive payments. Is it a Personal Retail (merchant) account suitable for business payments? | Phase 9 |
| 7.2 | The name customers should see as the bKash recipient | Phase 9 |
| 7.3 | Any other payment methods: Nagad, Rocket, bank transfer? | Phase 9 |
| 7.4 | For custom orders paid by bKash with an advance, is "rest before dispatch" right? (The design calls it a recommended default) | Phase 9 |

The website will never ask for a bKash PIN or OTP. Customers only type in the transaction ID, and Mimy marks it verified only after seeing the money in the bKash account. Until 7.1 and 7.2 are answered, the order page shows clearly-marked **test** bKash details, and `launch_check` blocks going live with checkout on.

## 8. Launch and technical decisions

| # | Question | Needed by |
|---|---|---|
| 8.1 | Domain name. Do you already own one? | Phase 6 |
| 8.2 | Hosting budget per month. I'll suggest options when we get there | Phase 6 |
| 8.3 | Email sending service. Free tiers are usually enough at the start | Phase 6 |
| 8.4 | Git: should I set up a repository (local or GitHub) so every phase is saved? | Any time |
| 8.5 | AI chat assistant: it's built and runs on this PC (gemma3:4b on your RTX 4050; it passed 26/26 of the English, Bangla and Banglish test conversations). For the live site the model has to run somewhere the server can reach privately: your own always-on PC with a secure tunnel, or a server with a GPU (costly). Or keep it off and Mimy answers everything (the default). Which do you prefer? | Phase 10 (built) |
| 8.6 | Who else helps Mimy and would need a staff account? | Any time (the owner adds them on the Roles page) |
| 8.6b | Bangla version: it's built and translated but switched off at your request. Tell me when you want it back (`BANGLA_ENABLED=true`) | Later |
| 8.6c | Discount codes for launch (e.g. an Eid or first-order code), if any. The demo has `DEMO10`; delete or switch it off before launch | Phase 11 (built) |
| 8.6d | Expense categories: the site uses supplies, fabric and stock, tailoring, packaging, courier, travel, marketing, equipment, rent, helpers, fees, other. Any to add or rename? | Phase 11 (built) |

## 8b. Needed to actually go live (Phase 6 is built and waiting on these)

| # | Item | Notes |
|---|---|---|
| 8.7 | A Linux server (VPS) | 2 GB RAM is enough. Any provider works; everything runs in Docker |
| 8.8 | Domain DNS access | To point the domain at the server, and to add the email provider's SPF/DKIM records |
| 8.9 | Email provider account with SMTP | Brevo, Mailgun, Amazon SES, Postmark, etc. The site only needs the SMTP login |
| 8.10 | Where off-site backups go | Any cloud storage (Backblaze B2, Google Drive, S3…). Nightly backups are ready; they just need a second home |
| 8.11 | Who gets server-error emails | Probably you |

Once these exist, the steps are in `deploy/README.md`. `manage.py launch_check` tells us exactly what is still missing.

## 9. Small things I noticed (no decision needed, just so you know)

- **The site now uses demo photos** from Unsplash (free licence, listed in `assets/demo/CREDITS.md`) so you can judge the design. They are not Mimy's work or Ferry's products. The most important content to send is real photos: a portrait of Mimy, 10–20 bridal/henna/hair looks (a few dark, moody ones work best for the home slideshow), one photo per service, and 2–3 photos per Ferry product. The About page also uses two demo studio photos and the Ferry page two craft photos (`static/img/demo/`).
- Local demo data from Phase 11 testing: a published 5-star review on FR-2026-00002, order FR-2026-00003 placed with `DEMO10`, a ৳10,000 cash payment recorded on INV-MT-2026-00001 and a ৳450 courier expense. They exist only in the local database.
- Customers who write to the chat in Bangla still get automatic replies in Bangla (the assistant matches the customer's language). Say if you'd rather it always answers in English.
- Completed bookings and orders don't yet send an email inviting a review; customers see the review form on their booking or order page. An invitation email is easy to add if you want it.

- The worker that sends emails was stopped in the preview panel, so test emails are queued in the local database. Nothing real was sent. (During Phases 9–10 I processed queued jobs once with `run_worker --once` to test payments and the assistant; captured emails are in Mailpit, nothing left this PC.)
- Local demo data now also has FR-2026-00002 (a checkout order, paid, delivered and completed) and a quote on FR-2026-00001. Automatic replies are switched on for Mimy's Touchup **in the local demo database only**, so you can try the assistant in MT-2026-00002's chat.
- The Ollama container (`docker compose --profile ai up -d ollama`) keeps the model in GPU memory for 30 minutes after the last use. Stop it any time with `docker compose stop ollama`.
- The demo database contains made-up bookings: MT-2026-00001 (confirmed) and MT-2026-00002 (new). The live site starts from a clean database (`setup_site`), so none of the demo data goes live.
- Mimy can now edit the About text, portrait, logo, map link, opening hours and search description herself in System admin → Businesses. I put "[demo]" sample text there to test it; replace it with the real text.
- On the sign-in page, the language switch and the "Sign in" link keep an awkward return address. This is cosmetic and I'll tidy it in Phase 6.
