# Mimy’s Touchup and Ferry | Data flows and UML
Companion to SYSTEM_DESIGN.md for Claude Code. IDs, endpoint names and table boundaries below are proposed implementation details. The existing specification governs business scope.

## 1. Customer journey
```mermaid
flowchart TD
  Browse["Browse portfolio or Ferry catalogue"] --> Intent{"Submit an enquiry or order?"}
  Intent -->|Yes| Login["Sign in or verify email"]
  Login --> Restore["Restore draft and review details"]
  Restore --> Brand{"Which business?"}
  Brand -->|Beauty| Beauty["Request date, services and location"]
  Brand -->|Ferry| Ferry["Checkout, request quote or share cart"]
  Beauty --> Chat["Open private conversation"]
  Ferry --> Chat
  Chat --> Account["Track quotes, booking, order and invoices"]
```

Ferry direct checkout can create an order without a quote when the entire price and availability are known. A WhatsApp or Messenger handoff uses the saved request reference and a reduced cart summary containing product options suitable for sharing. It excludes addresses, personal measurements and private media URLs.

## 2. Context DFD
```mermaid
flowchart TD
  C["Visitor or customer"] -->|"Account details, requests, messages, references"| P(("Website system"))
  P -->|"Availability, quotes, statuses, invoices"| C
  S["Mimy or owner"] -->|"Content, decisions and reconciliation"| P
  P -->|"Inbox, calendar, orders and reports"| S
  P -->|"Email job with recipient and secure link"| E["Email provider"]
  E -->|"Delivery result"| P
  P -->|"Approved facts and redacted chat context"| A["Local AI"]
  A -->|"Suggested reply or handoff"| P
  C -->|"Payment outside website"| B["bKash"]
  B -->|"Receipt or transaction history"| S
```

The website sends no payment request to bKash in the manual phase. Staff compare submitted references with account history. Customers leave the site to send a message in external apps. The website does not receive those messages automatically.

## 3. Level 1 logical DFD
```mermaid
flowchart TD
  C["Customer"] -->|"Credentials and contact details"| ID(("1. Identity"))
  ID -->|"Session and profile"| C
  ID --> D1[("D1 Accounts and roles")]
  C -->|"Service request or cart"| OP(("2. Enquiries and orders"))
  S["Staff"] -->|"Catalogue, quote, booking and order decisions"| OP
  OP -->|"Status and documents"| C
  OP --> D2[("D2 Catalogue, calendar and commercial records")]
  C -->|"Messages and photos"| CHAT(("3. Conversation"))
  S -->|"Reply or take over"| CHAT
  CHAT -->|"Private thread and unread state"| C
  CHAT --> D3[("D3 Messages and private media")]
  C -->|"Transaction reference"| PAY(("4. Payments"))
  S -->|"Verify or reject"| PAY
  PAY --> D4[("D4 Obligations and allocations")]
  PAY -->|"Verified amount"| OP
  OP -->|"Document and status events"| MAIL(("5. Notifications"))
  CHAT -->|"Unread or handoff events"| MAIL
  MAIL --> D5[("D5 Outbox and delivery log")]
  MAIL -->|"Email links"| C
  MAIL -->|"Handoff alert"| S
```

| Store | Main records | Read boundary |
|---|---|---|
| D1 | Account, profile, role, sessions | Own profile or authorised administration |
| D2 | Published product and service translations, request, quote revision, reservation, order, invoice | Public published content and redacted availability. Owners and staff see operational records |
| D3 | Thread, message, photo, moderation decision | Own thread or business staff. Approved photos served through access checks |
| D4 | Payment obligation, submission, allocation, reconciliation | Customer sees own payment status. Staff see verification records |
| D5 | Outbox, delivery attempts, audit records | Internal workers and permitted staff |

## 4. UML use cases
Mermaid flowchart notation depicts use case associations. A customer inherits public browsing. The owner inherits manager permissions.

```mermaid
flowchart TD
  V["Visitor"] --> Browse(["Browse and check dates"])
  C["Customer"] --> Enq(["Submit beauty enquiry"])
  C --> Order(["Place order or request quote"])
  C --> Thread(["Chat, accept quote and view invoice"])
  M["Business manager"] --> Ops(["Manage both businesses"])
  M --> Decide(["Issue quote, confirm booking and verify payment"])
  M --> Thread
  O["Owner"] --> M
  O --> Conf(["Manage roles and integrations"])
  C --> V
```

## 5. UML sequence | Beauty enquiry and confirmation
```mermaid
sequenceDiagram
  actor C as Customer
  participant W as Website
  participant D as PostgreSQL
  actor M as Mimy
  participant N as Email worker
  C->>W: Submit services, time, venue and optional photos
  W->>D: Create enquiry, thread and acknowledgement event
  W-->>C: Show request reference and private chat
  M->>W: Send quote revision with time and travel
  W->>D: Save immutable quote and queue summary
  N-->>C: Quote summary with secure link
  C->>W: Accept current quote revision
  W->>D: Record acceptance against that revision
  M->>W: Confirm appointment
  W->>D: Reserve time and create invoice and outbox event atomically
  alt Time overlaps booking or calendar block
    D-->>W: Reject transaction
    W-->>M: Offer a new time through a revised quote
  else Time reserved
    W-->>M: Appointment confirmed
    N-->>C: Confirmation and invoice link
  end
```

The reservation includes travel buffers. Store active appointments and calendar blocks in one reservation table with an exclusion constraint on artist and overlapping time range. Use half-open ranges so adjacent reservations can touch. Expired or superseded quote revisions fail acceptance. Artist confirmation checks the accepted revision again inside the transaction. One active booking per enquiry.

## 6. UML state machine | Beauty enquiry
```mermaid
stateDiagram-v2
  [*] --> Received
  Received --> Discussing
  Received --> Quoted
  Discussing --> Quoted
  Quoted --> Discussing: Changes requested
  Quoted --> Accepted: Customer accepts current revision
  Quoted --> Expired: Quote deadline passes
  Accepted --> Discussing: Terms or time need revision
  Accepted --> Confirmed: Artist reserves time
  Confirmed --> Completed
  Confirmed --> Cancelled
  Received --> Declined
  Discussing --> Declined
  Quoted --> Declined
  Accepted --> Declined
```

## 7. UML activity | Ferry checkout
```mermaid
flowchart TD
  Cart["Review cart and delivery location"] --> Channel{"Choose order channel"}
  Channel -->|Messaging| Share["Save request and share safe summary"]
  Channel -->|Website| Price{"Known price and availability?"}
  Share --> Quote["Discuss and send final quote"]
  Price -->|No| Quote
  Quote --> Accept["Customer accepts current quote"]
  Price -->|Yes| Order["Place order and issue invoice"]
  Accept --> Order
  Order --> Method{"Payment option"}
  Method -->|COD| Advance["Delivery plus 25–50% garment advance"]
  Method -->|bKash| Prepay["Pay required prepaid amount"]
  Advance --> Check["Submit reference for staff verification"]
  Prepay --> Check
  Check --> Valid{"Verified?"}
  Valid -->|Rejected| Check
  Valid -->|Yes| Prep["Produce or pack"]
  Prep --> Ship["Check dispatch balance and ship"]
  Ship --> Delivered["Deliver and reconcile remaining COD"]
```

| Dimension | Proposed transitions and guards |
|---|---|
| Request | Received → discussing → quoted → accepted and placed. Expiry or customer changes require a current quote. Direct checkout may place an order from a verified cart snapshot |
| Payment submission | Submitted → verified or rejected. A rejected attempt can be replaced. Verification records one allocation and cannot count a provider reference twice |
| Payment balance | Unpaid → partially paid → paid, derived from verified allocations. COD can remain partially paid after delivery until reconciled |
| Fulfilment | Awaiting required payment → ready to prepare → in production or packing → dispatched → delivered. Dispatch validates the agreed payment schedule. Cancellation or refund follows the policy once defined |

COD example in paisa or its displayed equivalent. A ৳2,000 garment order with a 30% advance and ৳120 delivery requires ৳720 now and ৳1,400 at delivery. Snapshot the final prices, options, discount, delivery rate and payment schedule at order placement. Payment verification compares provider, reference, actual amount and recipient account before allocation.

## 8. UML sequence | Ferry manual payment
```mermaid
sequenceDiagram
  actor C as Customer
  participant W as Website
  participant B as bKash
  actor M as Staff
  participant D as PostgreSQL
  W-->>C: Invoice and required payment
  C->>B: Pay outside website
  C->>W: Submit provider reference
  W->>D: Record pending submission
  M->>B: Check received transaction
  M->>W: Verify or reject with reason
  alt Payment verified
    W->>D: Lock balance and apply unique reference once
    W-->>C: Show verified amount and next order status
  else Payment rejected
    W->>D: Record rejection
    W-->>C: Show correction instructions
  end
```

## 9. UML sequence | Chat, moderation and AI handoff
```mermaid
sequenceDiagram
  actor C as Customer
  participant W as Website
  participant J as Worker
  participant A as Local AI
  actor M as Mimy
  C->>W: Send text and optional photo
  W-->>C: Store text and show photo pending
  W->>J: Queue moderation and eligible reply
  J->>J: Validate photo and classify
  J-->>W: Approve, reject or hold privately
  alt Auto reply eligible
    J->>A: Send approved facts and redacted recent text
    A-->>J: Return proposed reply or request handoff
    J->>W: Publish only if thread still eligible
  else Human needed or assistant unavailable
    J->>W: Mark thread for human and queue one alert
  end
  M->>W: Take over and reply
  W-->>C: Show staff reply and queue limited email
```

For low confidence, client escalation, negotiation or model failure, the worker chooses the human branch even if a model call already started. Staff takeover increments the conversation revision. AI jobs compare that revision before publishing, preventing a delayed reply from appearing after takeover. Use asynchronous moderation for JPEG, PNG and WebP. Verify decoded format and size, strip metadata and keep the image inaccessible until approved. Text can proceed independently. Chat labels distinguish staff from AI. The assistant receives no credentials, payment references, private media or write access to business actions.

## 10. UML class model | Requests and documents
```mermaid
classDiagram
  direction TB
  class Customer
  class Business
  class WorkRequest {
    kind
    status
    customerId
    businessId
  }
  class BeautyEnquiry
  class FerryRequest
  class Thread
  class QuoteRevision {
    revision
    expiresAt
    totalPaisa
  }
  class QuoteAcceptance
  class Appointment
  class Order
  class Invoice
  Customer "1" --> "*" WorkRequest
  Business "1" --> "*" WorkRequest
  WorkRequest "1" *-- "1" Thread
  WorkRequest "1" *-- "*" QuoteRevision
  QuoteRevision "1" --> "0..1" QuoteAcceptance
  WorkRequest <|-- BeautyEnquiry
  WorkRequest <|-- FerryRequest
  BeautyEnquiry "1" --> "0..1" Appointment
  FerryRequest "1" --> "0..1" Order
  Appointment "1" --> "0..*" Invoice
  Order "1" --> "0..*" Invoice
```

WorkRequest can be a common relational parent with exactly one typed child, enforced through guarded creation and integrity checks. Invoices have exactly one origin and one initial issue per origin. Additional issues are explicit amendments. Customer and brand ownership are derived from the parent record. Appointment and order each retain a stable reference to the accepted terms or direct checkout snapshot.

## 11. ER diagram | Commerce and payments
```mermaid
erDiagram
  FERRY_ORDER ||--|{ ORDER_ITEM : snapshots
  FERRY_ORDER ||--|{ PAYMENT_OBLIGATION : schedules
  FERRY_ORDER ||--o{ SHIPMENT : tracks
  FERRY_ORDER ||--|{ INVOICE : issues
  PAYMENT_OBLIGATION ||--o{ PAYMENT_SUBMISSION : receives
  PAYMENT_OBLIGATION ||--o{ PAYMENT_ALLOCATION : credits
  PAYMENT_SUBMISSION ||--o| PAYMENT_ALLOCATION : confirms
```

| Record | Minimum invariants |
|---|---|
| Order item | Snapshot quantity, product label, selected options, measurements where required, unit price and discount |
| Payment obligation | Store due event, amount and method. For COD use separate upfront and delivery obligations. Store reconciliation against delivery obligation |
| Payment allocation | Positive verified amount, one allocation per verified submission in the first release, unique verified provider reference |
| Invoice | Immutable issue snapshot, business-specific reference, order or appointment origin, amendment lineage |
| Audit event | Actor, action, target, previous and new status, timestamp, request ID. Exclude full secrets and private photo bytes |

## 12. Application and deployment
```mermaid
flowchart TD
  Browser["Customer and staff browsers"] --> App["Django web application"]
  App --> DB[("PostgreSQL")]
  App --> Media[("Private media storage")]
  Worker["Background worker"] --> DB
  Worker --> Media
  Worker --> Mod["Photo classifier"]
  Worker --> Model["Local model service"]
  Worker --> Email["Email adapter"]
```

Use one application with identity, beauty, Ferry, messaging and document modules. Local development uses simulated payment records and mail capture. Public deployment needs HTTPS, persistent private media, transactional mail and backups. The worker claims jobs with an atomic lease and uses retry limits. Outbox writes share the commercial transaction. Deduplicate outgoing jobs by event and recipient, and use provider idempotency where supported. Suggested defaults from the specification are 30-minute chat/email coalescing and one alert per unresolved handoff. Queue processing across retries remains best effort when a provider cannot confirm whether it accepted an email.

## 13. Application commands and acceptance checks

| Command | Actor and atomic result |
|---|---|
| Submit beauty enquiry or Ferry request | Verified customer. Save request, thread and acknowledgement once per submission key |
| Send or revise quote | Staff. Assign next revision under request lock, supersede pending revision and queue summary |
| Accept quote | Owning customer. Check current revision, expiry and status under lock. Ferry may place the order and create its invoice in the same transaction |
| Confirm appointment | Staff. Validate accepted quote and calendar, then create reservation, invoice and notification together |
| Verify payment | Staff. Check provider reference and obligation under lock, allocate once, and update readiness |
| Publish approved photo or AI reply | Worker. Recheck request/thread state and eligibility before making output visible |

| Verify with Claude Code | Expected outcome |
|---|---|
| Two customers request overlapping appointments and staff confirm concurrently | One reservation succeeds. The other stays unconfirmed and creates no invoice |
| Customer accepts a stale or expired quote | Command rejects it and shows current terms |
| Retry order placement and payment verification | One order, one initial invoice and one allocation |
| COD advance verified and parcel delivered | Remaining balance stays outstanding until staff reconcile it |
| Customer guesses another account's media or invoice URL | Access denied across every private entry point |
| Scanner times out or AI finishes after handoff | Photo remains quarantined. Late AI reply is suppressed |
| Repeated low-priority changes | In-app history retains all changes while email coalesces |
| Locale switches during sign-in and checkout | Draft, brand, language and BDT totals remain correct |

Claude Code should read this alongside SYSTEM_DESIGN.md. Build the foundation first, then validate each workflow against these diagrams before enabling it. Beauty services cover Mymensingh city, Nakla and Sherpur city. Ferry delivery is nationwide. Refund terms, live bKash account setup and courier selection remain open.
