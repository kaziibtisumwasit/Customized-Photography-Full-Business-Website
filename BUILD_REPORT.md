# White-Label Wedding Studio — Build & Validation Report

## Purpose
This project is a generic, reusable Django business platform for wedding photography and cinematography companies. `Your Studio` and the included logo/images are demo placeholders only. No prior studio-specific branding remains in the project.

## White-label controls
- Business/legal name, logo, inverted logo and favicon
- Body/background, surface, text, muted, accent, dark, header and footer colors
- Body background image and positioning
- Heading/body fonts, page width, border radius
- Header style, logo size, navigation CTA and editable navigation links
- Homepage slider timing/height/overlay/caption/grid/intro
- Animation enabled/style/speed
- Footer text, heading, description and copyright
- Phone, WhatsApp, email, address and social/contact links
- WhatsApp enquiry + booking message
- Package price visibility and online booking/payment feature switches
- Booking hold, advance percentage, booking prefix and crew capacity rules
- Payment methods (bKash, Nagad, bank transfer, gateway/manual methods)
- Invoice title/prefix/terms/footer and time-slot numbering
- Contract title/suffix/template/archive settings
- Website pages, reusable page components, packages, categories, add-ons, portfolio, gallery images, films/stories, services, testimonials and FAQ

## Seeded demo content
The `seed_demo_studio` command creates editable sample settings, navigation, social links, payment methods, packages, add-ons, services, FAQ, testimonials, crew, portfolio items, gallery images, stories and every reusable PageBlock type: Text, Image, Split, Quote, CTA, Divider, Marquee and Video.

## Validation performed in this environment
- Python `compileall`: PASS
- Prior studio branding scan: PASS (0 matches)
- Named template URL reference scan: PASS (160 references, 0 missing)
- SiteSettings → Customize Website field coverage: PASS (81/81 configurable model fields referenced)
- Reusable PageBlock demo coverage: PASS (8/8 types)
- Django runtime `manage.py check`: NOT EXECUTED because this environment cannot reach PyPI/DNS to install Django dependencies. Run it locally after `pip install -r requirements.txt`.

## Go-live warning
Demo identity, placeholder email/phone/WhatsApp/payment details, demo portfolio images, sample testimonials, demo crew and legal text must be replaced/reviewed before accepting real bookings.
