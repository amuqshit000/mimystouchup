# Acceptance checks

Every check from `SYSTEM_DESIGN_DIAGRAMS.md` section 13 and the end of `SYSTEM_DESIGN.md`, with the automated test that proves it. Run them all with:

```powershell
uv run pytest
```

Last full run: 2026-12-01, all tests passing (see the count in the run output).

## SYSTEM_DESIGN_DIAGRAMS.md §13

| Check | Expected | Proved by |
|---|---|---|
| Two customers request overlapping appointments and staff confirm concurrently | One reservation succeeds; the other stays unconfirmed with no invoice | `apps/billing/tests/test_booking.py::test_simultaneous_confirmations_cannot_double_book` (two threads, real PostgreSQL exclusion constraint); `test_bookings_may_touch_but_not_overlap`; `test_conflict_with_a_block_rolls_everything_back` |
| Customer accepts a stale or expired quote | Rejected, current terms shown | `apps/billing/tests/test_quotes.py::test_superseded_revision_cannot_be_accepted`, `test_expired_quote_cannot_be_accepted`, `test_accepting_twice_is_harmless`; `test_booking.py::test_a_revision_after_acceptance_needs_a_new_acceptance` |
| Retry order placement and payment verification | One order, one initial invoice, one allocation | `apps/core/tests/test_acceptance.py::test_retried_checkout_and_verification_count_once`; `apps/ferry/tests/test_orders.py::test_two_tabs_cannot_order_the_same_cart_twice`; `apps/payments/tests/test_payments.py::test_simultaneous_verification_counts_once` (two threads) |
| COD advance verified and parcel delivered | Balance stays outstanding until staff reconcile it | `apps/core/tests/test_acceptance.py::test_cod_balance_stays_outstanding_until_reconciled` |
| Customer guesses another account's media or invoice URL | Denied at every private entry point | `apps/core/tests/test_acceptance.py::test_every_private_entry_point_refuses_another_customer` (pages, chat, polling, invoices, share page and every customer action, both languages, plus staff pages); `apps/workflow/tests/test_chat.py::test_photo_privacy_through_its_lifecycle`, `test_guessing_random_photo_ids_finds_nothing`; `apps/billing/tests/test_booking.py::test_invoices_are_private`; `apps/ferry/tests/test_orders.py::test_orders_and_invoices_are_private`, `test_quote_request_keeps_measurements_and_photos_private` |
| Scanner times out or AI finishes after handoff | Photo stays quarantined; late AI reply suppressed | `apps/workflow/tests/test_chat.py::test_scanner_outage_keeps_photo_private_and_text_flowing`; `apps/assistant/tests/test_assistant.py::test_staff_takeover_discards_a_pending_reply`, `test_newer_messages_get_one_reply` |
| Repeated low-priority changes | In-app history keeps all changes; email coalesces | `apps/workflow/tests/test_chat.py::test_customer_message_notifies_staff_once_after_delay`, `test_email_skipped_if_message_already_read`; `apps/billing/tests/test_quotes.py::test_revision_supersedes_the_live_quote_and_its_queued_notice` |
| Locale switches during sign-in and checkout | Draft, brand, language and BDT totals stay correct | `apps/core/tests/test_acceptance.py::test_language_switch_and_sign_in_keep_the_checkout_right`; `apps/beauty/tests/test_enquiry.py::test_draft_survives_language_switch`; `apps/ferry/tests/test_cart.py::test_guest_cart_survives_sign_in_and_merges` (run with Bangla switched on, as the test settings do) |

## SYSTEM_DESIGN.md: final checklist

| Check | Proved by |
|---|---|
| Guest-to-sign-in keeps cart and enquiry drafts | `apps/ferry/tests/test_cart.py::test_guest_cart_survives_sign_in_and_merges`; `apps/beauty/tests/test_enquiry.py::test_guest_post_keeps_draft_and_asks_to_sign_in`; `apps/workflow/tests/test_drafts.py::test_session_draft_survives_login` |
| English and Bangla on mobile and desktop | `apps/core/tests/test_accessibility.py` (every page type, both languages); browser checks after each phase. The live site is English only for now (`BANGLA_ENABLED`), covered by `apps/core/tests/test_english_only.py` |
| Two customer accounts can't reach each other's thread, photo, order or invoice | See "guesses another account's URL" above; `apps/workflow/tests/test_chat.py::test_customers_cannot_reach_each_others_threads`; `apps/ferry/tests/test_cart.py::test_one_cart_cannot_touch_another` |
| Simultaneous bookings can't overlap and can be retried safely | `test_simultaneous_confirmations_cannot_double_book` (the losing request stays accepted, ready for a new quote) |
| Superseded quote, same reference verified twice, same confirmation resent | `test_superseded_revision_cannot_be_accepted`; `apps/payments/tests/test_payments.py::test_a_transaction_id_counts_once_across_orders`, `test_verify_counts_once_and_updates_the_invoice`; `apps/billing/tests/test_booking.py::test_repeat_confirmation_creates_nothing_new` |
| Only the current quote accepted, no payment counted twice, one invoice | as above, plus the database constraints `one_sent_quote_per_request`, `payment_reference_used_once`, `one_initial_invoice_per_order/appointment` |
| Real COD calculations | `apps/ferry/tests/test_orders.py::test_cod_plan_matches_the_owners_example` (the owner's ৳2,000 / 30% / ৳120 example), `test_cod_advance_is_on_the_discounted_price_and_rounds_up_to_a_taka`, `test_cod_advance_must_be_25_to_50_percent` |
| Unverified deposit | `apps/payments/tests/test_payments.py::test_work_starts_only_after_the_advance_is_verified`, `test_bkash_balance_must_be_paid_before_dispatch` |
| Custom quote changes | `apps/ferry/tests/test_orders.py::test_a_change_needs_the_customers_acceptance` |
| Unsafe uploads, scanner outage | `apps/workflow/tests/test_chat.py` (moderation tests), `apps/core/tests/test_images.py` |
| AI handoff | `apps/assistant/tests/test_assistant.py::test_handoff_marks_the_chat_and_emails_mimy_once`, `test_model_outage_hands_over`, `test_invented_prices_are_never_posted`; `manage.py ai_evaluate` (26/26 with gemma3:4b) |
| Production recoverability with database and media backups | Restore drill on 2026-12-01 with `deploy/verify_backup.sh`: dump and files archive restored into a temporary database, all 59 tables present with matching row counts, 59 files readable. Repeat on the server before launch (deploy/README.md, "Backups") |

## Business tools (Phase 11)

Discount codes: `apps/promotions/tests/test_codes.py` (limits, dates, eligibility, the last use under two simultaneous checkouts, rate-limited guessing). Reviews: `apps/reviews/tests/test_reviews.py` (only completed requests, moderation before publishing, edits re-moderated). Expenses, beauty payments and reports: `apps/expenses/tests/test_money_reports.py` (invoiced vs received vs outstanding vs expenses by brand, Bangladesh-time months, CSV safety).
