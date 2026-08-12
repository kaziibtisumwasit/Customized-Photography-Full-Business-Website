# White-Label Wedding Studio — Django Website & Business Management Platform

A long-lived, upgradeable **white-label Django foundation** for wedding photography & cinematography businesses. The included “Your Studio” identity is demo content only and is intended to be replaced from the management dashboard. The project combines a clean image-led public website with a dedicated **frontend Business Management dashboard** for staff. Django's built-in admin is kept separately as a technical/super-admin fallback.

## Premium No-Code Edition (2026)

This build adds a dedicated **Customize Website** control center at:

`/management/customize-website/`

The business owner can change the public website without editing Python, HTML or CSS, including:

- business/legal name, primary/inverted logo and favicon;
- body, surface, text, muted, accent, dark, header and footer colours;
- optional body background image and position;
- heading/body typography, page width, border radius and logo size;
- glass / solid / transparent header style;
- navigation labels, URLs, order, header/footer placement and CTA;
- full-screen homepage slider timing/height/overlay, captions, intro and grid layout;
- editorial / cinematic / minimal animation style and animation speed;
- footer heading, description, address, copyright, phone, email and social links;
- WhatsApp number, global WhatsApp button and configurable package/date/time booking message;
- online booking/payment switches, advance percentage, temporary hold duration and crew capacity;
- payment methods (bKash, Nagad, bank transfer or future instruction/link-based methods);
- invoice identity, numbering prefix, time-slot boundaries, terms and delivery defaults;
- versioned contract template and client signing workflow;
- page hero text, images and reusable blocks including editorial text, image, split, quote, CTA, divider, marquee and film-link blocks;
- packages, categories, package inclusions, add-ons, portfolio, galleries, stories, services, testimonials and FAQs.

The public visual direction is an **original premium demo design** influenced by premium editorial wedding-studio patterns: image-first storytelling, oversized serif typography, restrained navigation, cinematic films and spacious contact forms. It does **not** copy another studio's code, photographs, logo or exact page design.

### Website and WhatsApp booking

Clients can either continue the database-backed booking workflow or choose **Place Booking through WhatsApp** after checking a date/time. The WhatsApp message is prepared from the selected package, date, time and venue placeholders. The number and message template are editable from **Customize Website**.

### Email automation included

- New website booking hold → client email + admin notification email.
- Payment submitted → client receipt + admin review email.
- Payment verified → booking-confirmed email.
- Invoice → staff can email the generated PDF directly from the invoice screen.
- Contract → staff can email the contract PDF plus the secure client signing URL.
- General contact inquiry → admin notification email.

With the default console email backend, messages print in the terminal for local testing. Configure SMTP/environment credentials before production use.

## White-label principle

The project does **not** belong to a preconfigured photography brand. `Your Studio` is only starter/demo content. After installation, go to **Business Management → ✦ Customize Website** and replace the business name, legal name, logos, favicon, colors, typography, header, footer, WhatsApp, phone, address, email, invoice prefix, contract identity, booking rules and feature switches. Then edit Website Pages, Page Components, Packages, Portfolio, Stories, Services, Testimonials, FAQ, Navigation, Social Links and Payment Methods. No Python/template edits are required for these business-facing changes.

The seeded portfolio images, testimonials, social URLs, payment details, crew records and contract text are visibly marked or structured as demo data and should be replaced before launch.

## Public experience

The homepage is intentionally minimal:

- full-screen image portfolio slider;
- selected portfolio image grid;
- premium navigation and footer only;
- no crowded marketing sections on the home screen.

Separate pages handle packages, services, films, stories, about, FAQ, contact, client booking and account flows.

## Staff experience

Primary business dashboard:

`/management/`

Technical Django admin fallback:

`/secure-admin/`

The frontend management dashboard contains:

- **Customize Website — A–Z no-code public-site control center**

- Overview / business metrics
- Bookings
- Multi-event schedule (Holud, Wedding, Reception, etc.)
- Event calendar
- Availability & resource blocks
- Inquiries
- Clients
- Crew members / assignment / unavailability
- Payments and payment verification
- No-code Payment Methods (bKash, Nagad, bank accounts, hosted payment links/instructions)
- Invoices
- Contracts and versioned contract template
- Packages / categories / package inclusions
- Add-ons
- Portfolio and gallery images
- Website Pages and reusable Page Components
- Navigation links and social/contact links
- Stories
- Services
- Testimonials
- FAQ
- Business settings: logos, favicon, colors, animation, feature switches, invoice identity and booking rules

## Core booking workflow

`Package → Date/time availability → Client details → Temporary hold → Advance payment popup → Payment submission → Staff verification → Confirmed booking → Invoice → Contract → Client acceptance → Studio countersignature`

Availability is **resource-aware**. A package consumes its required number of photographers and cinematographers during each overlapping event period. Multi-event functions are also counted when calculating availability.

## Invoice serial system

Official invoice numbers are generated from the **invoice issue date** plus the booking's primary start-time slot:

- Morning → `INVYYYYMMDD-1`
- Day → `INVYYYYMMDD-2`
- Evening / night → `INVYYYYMMDD-3`

Example for 12 August 2026:

- `INV20260812-1`
- `INV20260812-2`
- `INV20260812-3`

The slot boundaries are editable from **Business Settings**. Defaults are:

- Morning: before 12:00
- Day: 12:00–16:59
- Evening/night: 17:00 onward

If two invoices must exist on the same date in the same slot, the system preserves uniqueness with a safe suffix such as `INV20260812-1-02` rather than overwriting a document.

## Invoice details

Each invoice snapshots and displays:

- Invoice number
- Booking number
- Client name, phone and email
- Event / date / time / venue
- Package name and category
- Number of photographers
- Number of cinematographers
- Album status/details
- Printed-photo quantity and size
- Delivery method
- Package inclusions
- Add-ons
- Travel/other approved charges
- Discount
- Total
- Verified amount paid
- Balance due
- **Important Terms & Conditions at the bottom of the invoice**

Delivery is selected from the management dashboard using radio-style controls:

- Google Drive
- Pen Drive
- DVD
- Multiple methods
- Other

## Invoice → Contract synchronization

The invoice is the document snapshot source for the contract. When a contract is generated:

- the invoice number is copied automatically;
- the same client snapshot is used;
- the same event snapshot is used;
- the same package / crew / album / print / delivery information is used;
- the same financial snapshot is used.

This prevents an invoice and its contract from silently disagreeing if someone later edits the working booking record.

A finalized invoice is locked. Material changes should be handled by a new amendment/version rather than rewriting the historical record.

## Contract system

The website generates a versioned Photography & Cinematography Services Agreement with:

- Contract number
- Linked invoice number
- Client details
- Complete multi-event schedule
- Package / crew / deliverables
- Album / printed-photo / delivery details
- Financial summary
- Terms snapshot
- Portfolio/marketing consent
- Client acceptance metadata
- Studio countersignature
- PDF version
- SHA-256 document hash

The contract wording is provided as a professional working template. **Before accepting real client signatures, have a qualified Bangladesh lawyer review the final terms, stamp requirements, cancellation/refund policy, copyright/licensing language and electronic-signature workflow.**

## Technology

- Python 3.13
- Django 5.2 LTS line (pinned to 5.2.17 security patch)
- PostgreSQL in production; SQLite for local development
- ReportLab for invoice / contract PDFs
- WhiteNoise for static assets
- Gunicorn for WSGI production serving
- Responsive Django Templates + CSS + vanilla JavaScript

## Fastest macOS setup

After extracting the project, double-click:

`INSTALL_AND_RUN_MAC.command`

It creates the virtual environment, installs requirements, creates/applies migrations, seeds editable demo business data, runs `python manage.py check`, and starts the local server. For normal future use, double-click `RUN_LOCAL_MAC.command`.

`PREVIEW.html` can be opened directly in a browser before installing Django; it is only a visual preview and does not simulate the real database/email/PDF workflow.

## First local setup on macOS

```bash
cd Wedding-Studio-White-Label-Django
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Generate migrations once and commit them

This handoff intentionally keeps models readable and lets Django create the initial migrations in your installed environment:

```bash
python manage.py makemigrations accounts core packages bookings portfolio contracts
python manage.py migrate
```

**Commit those generated migration files to Git before production deployment.** Future model changes should create normal incremental migrations and those migrations must also be committed.

### Seed the white-label demo data

```bash
python manage.py seed_studio_platform
python manage.py createsuperuser
python manage.py runserver
```

Open:

- Public website: `http://127.0.0.1:8000/`
- Business Management: `http://127.0.0.1:8000/management/`
- Technical Django Admin: `http://127.0.0.1:8000/secure-admin/`

## Before accepting real bookings

1. Confirm the final package prices and inclusions.
2. Set real photographer/cinematographer capacity.
3. Add actual crew members if using staff-count capacity mode.
4. Configure the booking hold duration and advance percentage.
5. Add verified bank-transfer information.
6. Review the bKash-to-bank instructions.
7. Review invoice Terms & Conditions in Business Settings.
8. Have the contract template reviewed professionally for the operating jurisdiction.
9. Add real portfolio photographs and film links.
10. Configure transactional email.
11. Configure persistent private media/object storage for contracts, invoices and payment proof.
12. Generate and commit migrations.
13. Run tests and `python manage.py check --deploy` before deployment.

## Payment workflow

The payment-method model supports configurable client-visible records such as:

- Bank Transfer
- bKash
- Nagad
- instruction/link-based payment methods added later from Management

A new payment provider can be added as an instruction/manual-verification method without code. A genuinely new payment gateway API still requires a tested integration.

The website never asks for a PIN, OTP or password. A submitted transfer remains under review until a staff member verifies it. Payment verification can confirm the booking and refresh an existing draft invoice.

## Temporary hold expiry

Schedule this command periodically:

```bash
python manage.py expire_holds
```

## Production settings

Minimum production configuration:

- `DEBUG=False`
- strong `DJANGO_SECRET_KEY`
- PostgreSQL `DATABASE_URL`
- correct `ALLOWED_HOSTS`
- HTTPS
- correct `CSRF_TRUSTED_ORIGINS`
- transactional email credentials
- persistent private media/object storage
- database backups
- error monitoring
- scheduled hold expiry

Then run:

```bash
python manage.py check --deploy
```

Do not use Django's development server for a production deployment.

## Main URLs

Public:

- `/`
- `/services/`
- `/packages/`
- `/portfolio/`
- `/films/`
- `/stories/`
- `/about/`
- `/contact/`
- `/faq/`
- `/accounts/dashboard/`

Staff:

- `/management/`

Technical fallback:

- `/secure-admin/`

## Project philosophy

The project favors the same direct Django approach used in the user's earlier learning projects: explicit models, forms, views, templates and readable business logic rather than hiding the workflow behind a large framework of abstractions. Complex document and availability rules are isolated in small service modules and include comments explaining why the important safeguards exist.


## No-code business customization

The Business Management dashboard now controls brand logos, favicon, public colors, animation style/speed, navigation, social links, editable page hero/content, package data, portfolio, services, testimonials, FAQs, payment methods, invoice identity/terms, contract template, booking settings and contact details. New bKash/Nagad/bank/gateway records can be added from **Management → Payment Methods** without changing Python code.

For security and correctness, truly new application logic (for example integrating a brand-new external payment API, changing authentication, or inventing a new booking algorithm) still requires development and testing; the business-facing configuration and content do not.
