# Website audit, 2 December 2026

## Status: all 25 findings fixed (same day)

Checks after the fixes:
- 421 tests pass, including 2 new template-hygiene tests.
- ruff and djlint are clean, and Bangla is 1510/1510 translated.
- I re-checked in the browser at 375 px and 1366 px:
  - The page checker reports no issues.
  - "Added to your cart" now appears in view, with "View cart".
  - Choosing a delivery area keeps the scroll position (607 → 607 px) and focus.
  - The calendar keeps focus on "Next month".
  - With the dev server stopped, the network-error notice appeared, and "Try again" worked once it was back.
  - Error text is #f3a6a0 (8.1:1).
  - Buttons show the hand cursor, and their transitions name specific properties.
  - On a phone, the home page loads only WebP images and no Bengali font (an 840-byte ৳-only font instead). It now loads 775 KB instead of 1,081 KB.

How some items were fixed:
- **2 (live-update failures):** a translated notice in `base.html` plus handlers in `site.js`. In local development the `django-htmx` debug script replaces the page with Django's error screen on 4xx/5xx; that script only loads with DEBUG on, so the live site shows the notice.
- **4 (cart jump):** the cause was the browser's scroll anchoring locking onto the footer while the cart block was swapped. The fix is stable IDs plus `site.js` restoring the scroll position on htmx swaps.
- **14 (full-size photos):** `build_variants` now also writes a WebP at the original width, and `demo_photos` replaces files instead of duplicating them. With the owner's OK, the 86 unused duplicate originals and their 110 resized copies (196 files, 14.8 MB) were deleted from `var/media`. They were re-checked against every file field in the database first; all 50 in-use files and the private customer photos were left alone, and every photo on the public pages still loads.
- **15 (taka font):** a ৳-only font, `scripts/fetch_fonts.py`'s `taka_fonts()`. The Noto Bengali fonts are now listed only for Bengali pages, because Chrome fetched them whenever they were in a font list at all.
- **16 (error wording):** `apps/core/forms.py` `ClearErrorsMixin` writes "Please fill this in.", "Please choose one." and similar. Correction to the original report: the error summaries already linked to their fields.
- **20 (scrolling strip):** it now moves only as you scroll (a `data-drift` row), so it never moves on its own.
- **Also fixed:** phone fields now use `type="tel"` through a shared `TelInput` widget.

**How this was done**
- Three skills: frontend-design, ui-ux-pro-max and senior-frontend.
- The ui-ux-designer agent read the templates and CSS.
- A browser pass over every public page at 375 px and 1366 px, using the senior-frontend page checks (accessible names, labels, image sizes, headings, overflow, text size).
- Keyboard tests with real Tab presses.
- Customer journeys, including unhappy paths: adding to the Ferry cart, choosing a delivery area, checkout, the enquiry form and calendar navigation.
- Page-weight measurement.

Every finding below was checked in the browser or the code. The agent's suggestions that weren't confirmed are listed separately.

## Already fixed during the audit

| What | Where | Fix |
|---|---|---|
| A regex in my earlier copy-fix pass replaced the start of 10 `class` attributes with an invisible control byte. Styling was lost: the portfolio title rendered at body size, the stock badge was missing on every Ferry card, and the trust chips, breadcrumbs and taglines were unstyled. | portfolio.html:10, product_card.html:16, ferry/landing.html:67, header.html:10, ferry/_header.html:6, nav_links.html:7, service_detail.html:18, ferry/product_detail.html:30, gallery_item.html:7, home.html:222 | Restored. A new test, `apps/core/tests/test_template_hygiene.py`, now fails on control characters or malformed class attributes. |
| The same pass deleted the faded "next month" placeholder, so the month name jumped right on the last bookable month. | beauty/_calendar.html | Restored |
| Installing the skills put third-party Python into `.claude/`, which made `ruff check .` fail (56 errors in code that isn't ours). | pyproject.toml | `.claude` excluded from ruff |

## Critical (blocks or misleads customers)

1. **Inline form errors fail contrast.** `.form-stack .errorlist` uses red-700 (#b4382f): 2.7:1 on cards, 3.2:1 on the page; WCAG needs 4.5:1. *Fix:* use red-800 (#f3a6a0, 8.1:1), like the error summaries.
2. **No feedback when a live update fails.** The 11 htmx actions (Ferry filters, cart quantity and area, calendar months, chat) have no error handling. On a weak phone connection, tapping does nothing and nothing explains why. *Fix:* a global `htmx:responseError` / `htmx:sendError` handler that shows a short message with a retry.
3. **"Added to your cart" is out of sight on phones.** After adding, the page jumps to the form, but the confirmation is about 1,100 px above, and there's no "View cart" link. *Fix:* show the message (with a View cart button) next to the Add to cart button.
4. **Choosing a delivery area jumps the page.** The htmx swap replaces the whole cart section, including the focused radio button. In the test, the page landed about 560 px below the Check out button, and keyboard focus was lost. *Fix:* swap only the summary, or restore focus and scroll after the swap.

## High

5. **Fixed header and phone dock can hide focused fields** (WCAG 2.2 Focus Not Obscured). There's no `scroll-padding`. *Fix:* `scroll-padding-top` for the header height, `scroll-padding-bottom` about 6 rem on phones, and hide the dock while a field has focus.
6. **Calendar month change loses keyboard focus** (focus drops to the top of the page). *Fix:* refocus the prev/next link after the swap.
7. **The enquiry form only says "You'll need an account" at the very end,** after four sections, and photos can't be added before signing in. *Fix:* say it in the intro.
8. **Buttons use `transition: all`,** so the focus ring fades in from near-black over 0.3 s. *Fix:* list only the properties that change.
9. **Buttons show the plain arrow cursor** (Tailwind 4 default). *Fix:* `button:not(:disabled), summary { cursor: pointer }`.
10. **Two chat forms don't disable their send button while sending** (double-send risk). *Fix:* `hx-disabled-elt` plus a "Sending…" label.
11. **Calendar is below the fold on phones.** The intro, legend and enquiry card come first. *Fix:* show the calendar first on small screens.
12. **"How booking works" sits far down the home page on phones,** after several tall photo sections. *Fix:* move the three steps up under the trust strip, or merge them into it.

## Medium

13. **Phone and name fields lack autofill hints** (enquiry `contact_phone`, account `full_name` and `phone`). Ferry checkout already does this right (`autocomplete="tel"`, `inputmode="tel"`).
14. **Ferry and Touchup photos fall back to full-size JPEGs on phones** (up to 306 KB each) because the source photos are narrower than 960 px, so only a 480 px WebP exists. *Fix:* also generate a WebP at the original width. Housekeeping: re-running `demo_photos` left duplicate photo files in `var/media`.
15. **A 187 KB Bengali font downloads on English pages** only to draw the taka sign ৳ (it sits in the Bengali Unicode block). *Fix:* serve a tiny ৳-only font subset.
16. **Form error wording is generic** ("This field is required."), and summary items don't link to their fields. *Fix:* say what to enter, and link each item to its field.
17. **Adding to cart with missing options leaves the address at `…/add/`,** so a refresh re-sends the form. *Fix:* redirect back to the product page with the errors.
18. **Payment choice cards show no selected state** at checkout. The cart quantity select is about 30 px tall (target 44 px).
19. **Input focus ring is weak:** `focus:ring-accent/20` replaces the strong global focus outline.
20. **The scrolling marquee never pauses** (WCAG 2.2.2 moving content). *Fix:* pause it when off screen or on hover.
21. **The 3D page transition** (about 1.1 s per page) still runs. It wasn't part of the chosen "balanced" motion set and slows multi-step flows. *Fix:* a 200 ms crossfade, or remove it.
22. **Leftover arrows and mixed corner radii** against the chosen style: "← Continue shopping", "← Mimy's Touchup" in the Ferry menu, and the dock's arrow icon. `rounded-3xl` cards and inputs and the rounded product gallery sit alongside square cards.

## Low

23. **The About page sets whole paragraphs in Bodoni at 28 px.** It's beautiful for a line, tiring for paragraphs.
24. **The quote band text sits on a 40 % overlay;** 70 % would be safer for contrast on busy photos.
25. **Footer links are 20 px tall.** They pass WCAG 2.5.8 thanks to their spacing, but are small for thumbs.

## Checked and fine

- No horizontal scrolling on any page at 375 px or 1366 px.
- One `<h1>` per page, with no skipped heading levels.
- Every image has alt text and a width and height.
- Every form field has a label. Body text is 17 px.
- Focus rings show on Tab.
- Reduced motion is respected.
- Both palettes pass the contrast tests.
- Checkout and enquiry validation work well: an error summary, messages on each field, `aria-invalid` and `aria-describedby`, and the customer's input is kept.
- The cart total updates live with delivery (৳1,650 + ৳120 = ৳1,770).
- The calendar month is kept in the address, so it can be shared.
- The availability calendar fits on one screen (6-week January at 1366×768).
- About 1.08 MB is transferred on the home page on a phone. Most of it is the photos and fonts noted above.

## Not verified

- **Real-device behaviour of the phone keyboard with the fixed dock (Android or iOS).** This is the agent's concern; it needs a real phone.
- **Sign-in and sign-up pages while logged out.** I didn't sign out of your session in the browser.
- **Placing a real order or submitting an enquiry end to end.** Validation was tested, but no order was placed. The test left one kurti in the local cart.

**Agent suggestions not adopted as findings:**
- reordering the enquiry form (date before services)
- adding −/+ steppers for people counts
- phone sign-in with a one-time code

These are design opinions worth discussing, not errors.
