# White-Label Studio — No-Code Website Customization

Primary control center: `/management/customize-website/`

This is the business-owner interface. It changes database-backed website settings and content; you do not edit Python, templates or CSS for normal business updates.

## A–Z controls

1. **Brand** — business name, legal name, tagline, primary/inverted logo, favicon, SEO description.
2. **Theme** — body/surface/text/muted/accent/dark colours, optional body background image, typography, page width and corner radius.
3. **Header** — glass/solid/transparent style, background/text colour, logo width, main CTA.
4. **Navigation** — create, remove, reorder and choose header/footer placement for links.
5. **Homepage** — slider duration/height/overlay, captions, optional intro, portfolio grid columns/gap, slider/portfolio image selection.
6. **Animations** — on/off, Editorial/Cinematic/Minimal style and speed; reduced-motion browser preferences are respected.
7. **Footer** — background/text colour, heading, description, contact/address, copyright, navigation and social links.
8. **Contact** — phone, email, admin-notification email, business address, contact form, social URLs.
9. **WhatsApp** — public WhatsApp number, floating enquiry button, booking button and booking-message template. Supported placeholders: `{package}`, `{date}`, `{time}`, `{venue}`.
10. **Booking** — package-price visibility, online booking, payment collection, temporary hold, advance %, capacity mode and crew limits.
11. **Payment Methods** — add/edit/disable bKash, Nagad, bank transfer and other instruction/link-based methods. New third-party gateway API code is deliberately not fabricated by the CMS.
12. **Invoices** — title/prefix, time-slot boundaries, footer, terms, PDF, lock/finalize and email-to-client action.
13. **Contracts** — title/suffix, versioned terms template, PDF, client signing page, email signing link, studio countersign and retained historical snapshots.
14. **Pages** — home/about/services/packages/portfolio/films/contact/FAQ/privacy/terms hero text, body, hero image and CTA.
15. **Page Components** — text, image, split, quote, CTA, divider, marquee and film-link blocks with ordering and themes.
16. **Content modules** — packages, categories, inclusions, add-ons, portfolio galleries, films/stories, services, testimonials and FAQs.

## Safe customization boundary

Business content, presentation and supported workflows are no-code. Security-sensitive changes such as a new authentication design, a new payment gateway API, arbitrary Python code, or changes to the booking algorithm still require development, testing and deployment. This boundary is intentional and prevents a business setting from silently weakening the application.
