# White-Label Wedding Studio Architecture

## 1. Application layers

### Public brand website
Image-first portfolio experience, package discovery, availability and booking.

### Client area
Booking status, invoice/contract links and document acceptance.

### Frontend Business Management
`/management/` is the normal staff workplace. It is a custom responsive interface rather than Django's raw model admin.

### Technical Django Admin
`/secure-admin/` is kept for a superuser/developer as a fallback and database-level administration tool.

## 2. Django apps

- `accounts` — email-based users and client portal
- `core` — settings, services, testimonials, FAQ, contact and public pages
- `packages` — categories, packages, package inclusions and add-ons
- `bookings` — clients, events, crew, availability, holds, payments and assignments
- `portfolio` — portfolio projects, gallery images, films and stories
- `contracts` — invoices, invoice items, contract templates, versions, PDFs and signatures
- `management` — custom staff-facing frontend management dashboard

## 3. Booking state machine

`HELD → PAYMENT_REVIEW → CONFIRMED → COMPLETED`

Alternative terminal states: `EXPIRED`, `CANCELLED`.

A payment is not considered successful merely because a client submitted a transaction ID or screenshot. Staff verification is the trust boundary.

## 4. Availability

For every requested event date/time:

1. get configured photographer/cinematographer capacity;
2. subtract active staff unavailability or manual capacity blocks;
3. subtract resources used by overlapping holds/payment-review/confirmed bookings;
4. include overlap from all `BookingEvent` rows for multi-function bookings;
5. compare remaining capacity to the selected package's crew requirements;
6. re-check inside the booking-creation transaction before creating the hold.

## 5. Invoice numbering

`INVYYYYMMDD-SLOT`

- slot `1` = morning
- slot `2` = day
- slot `3` = evening/night

The date is the official invoice issue date. Slot boundaries live in `SiteSettings` so the business can change them without code edits.

Collision rule: append `-02`, `-03`, etc. when more than one invoice exists for the same date/slot.

## 6. Immutable document snapshots

The editable Booking is a working business record. An issued/finalized document must not depend on the future state of that record.

Invoice stores snapshots of:

- client;
- event schedule;
- package name/category/crew/features;
- album/prints/delivery;
- package price/add-ons/travel/advance;
- totals;
- invoice terms.

Contract generation uses the invoice snapshot as its primary source, including the same invoice number. This intentionally makes invoice and contract agree even after later booking edits.

## 7. Document lifecycle

### Invoice
Draft/issued invoice can be refreshed from the booking until it is finalized. After finalization it is treated as locked history.

### Contract
New material terms create a new contract version. Client acceptance and Studio countersignature are recorded on that version, and the generated PDF receives a SHA-256 hash.

## 8. Public homepage

The homepage is deliberately restrained:

- full-viewport image slider;
- selected portfolio image grid;
- minimal navigation/footer.

Services, package explanations, stories and business information are kept on their own pages so the portfolio imagery remains the visual focus.

## 9. Production persistence

Production should use PostgreSQL plus persistent/private object storage for uploaded payment proof and generated legal/financial documents. Static frontend assets can be served through the normal static pipeline/CDN.

## 10. Migration policy

Generate initial Django migrations after installing requirements, review them, and commit them before the first production deployment. Every future model change must ship with an incremental migration. Never regenerate a fresh initial migration set on each deployment.
