from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from apps.contracts.models import ContractTemplate
from apps.core.models import FAQ, NavigationLink, PageBlock, PaymentMethod, Service, SitePage, SiteSettings, SocialLink, Testimonial
from apps.packages.models import Addon, Package, PackageCategory, PackageFeature
from apps.portfolio.models import PortfolioImage, PortfolioItem, Story
from apps.bookings.models import CrewMember


PACKAGE_DATA = [
    {
        'category': 'Photography', 'name': 'Keepsake', 'eyebrow': 'Photography', 'price': 7999,
        'photographers': 1, 'cinematographers': 0, 'duration': '4 hours',
        'printed': 80, 'print_size': '4R', 'delivery': 'GOOGLE_DRIVE',
        'features': ['1 photographer', '4 hours of coverage', 'Capture as much as possible', '80 specially edited photographs', '80 printed copies in 4R size', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photography', 'name': 'Chronicle', 'eyebrow': 'Photography', 'price': 14999,
        'photographers': 2, 'cinematographers': 0, 'duration': '4 hours',
        'printed': 100, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['2 photographers', '4 hours of coverage', 'Capture as much as possible', '100 specially edited photographs', '100 printed copies', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photography', 'name': 'Signature', 'eyebrow': 'Photography', 'price': 22999,
        'photographers': 2, 'cinematographers': 0, 'duration': '4 hours',
        'printed': 100, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['1 chief photographer', '1 senior photographer', '4 hours of coverage', '100 specially edited photographs', '100 printed copies', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photography', 'name': 'Heirloom', 'eyebrow': 'Premium Photography', 'price': 36999,
        'photographers': 3, 'cinematographers': 0, 'duration': '5 hours',
        'printed': 150, 'print_size': '', 'delivery': 'PENDRIVE',
        'features': ['1 chief photographer', '2 senior photographers', '5 hours of coverage', '150 specially edited photographs', '150 printed copies', 'Raw photographs delivered on a pen drive'],
    },
    {
        'category': 'Outdoor', 'name': 'Golden Hour', 'eyebrow': 'Outdoor Photography', 'price': 9999,
        'photographers': 1, 'cinematographers': 0, 'duration': '4–5 hours',
        'printed': 0, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['1 chief photographer', '4–5 hours of coverage', 'Capture as much as possible', '100 specially edited photographs', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photo + Film', 'name': 'Classic Reel', 'eyebrow': 'Photo + Film', 'price': 13999,
        'photographers': 1, 'cinematographers': 1, 'duration': '4 hours',
        'printed': 80, 'print_size': '4R', 'delivery': 'GOOGLE_DRIVE',
        'features': ['1 photographer + 1 cinematographer', '4 hours of coverage', '80 specially edited photographs', '80 printed copies in 4R size', '1 cinematic trailer, approx. 1.5–2 minutes', '1 edited full film, approx. 25–30 minutes', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photo + Film', 'name': 'Silver Screen', 'eyebrow': 'Photo + Film', 'price': 19999,
        'photographers': 2, 'cinematographers': 1, 'duration': '4 hours',
        'printed': 100, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['2 photographers + 1 cinematographer', '4 hours of coverage', '100 specially edited photographs', '100 printed copies', '1 cinematic trailer, approx. 2–3 minutes', '1 edited full film, approx. 30–35 minutes', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Photo + Film', 'name': 'Director’s Cut', 'eyebrow': 'Photo + Film', 'price': 26999,
        'photographers': 2, 'cinematographers': 2, 'duration': '4–5 hours',
        'printed': 100, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['2 photographers + 2 cinematographers', '4–5 hours of coverage', '100 specially edited photographs', '100 printed copies', '1 cinematic trailer, approx. 2–3 minutes', '1 edited full film, approx. 35–45 minutes', 'Raw photographs via Google Drive'],
    },
    {
        'category': 'Premium Cinema', 'name': 'Premiere', 'eyebrow': 'Premium Photo + Film', 'price': 31999,
        'photographers': 2, 'cinematographers': 1, 'duration': '5 hours',
        'printed': 150, 'print_size': '', 'delivery': 'PENDRIVE',
        'features': ['1 chief + 1 senior photographer', '1 cinematographer', '5 hours of coverage', '150 specially edited photographs', '150 printed copies', '1 cinematic trailer, approx. 2–3 minutes', '1 edited full film, approx. 35–40 minutes', 'Raw files delivered on a pen drive'],
    },
    {
        'category': 'Premium Cinema', 'name': 'Grand Premiere', 'eyebrow': 'Premium Photo + Film', 'price': 49999,
        'photographers': 3, 'cinematographers': 2, 'duration': '5 hours',
        'printed': 150, 'print_size': '', 'delivery': 'PENDRIVE',
        'features': ['1 chief + 2 senior photographers', '2 cinematographers', '5 hours of coverage', '150 specially edited photographs', '150 printed copies', '1 cinematic trailer, approx. 3–4 minutes', '1 edited full film, approx. 45–60 minutes', 'Raw files delivered on a pen drive'],
    },
    {
        'category': 'Premium Cinema', 'name': 'Legacy', 'eyebrow': 'Premium Photo + Film', 'price': 69999,
        'photographers': 4, 'cinematographers': 3, 'duration': '5–6 hours',
        'printed': 200, 'print_size': '', 'delivery': 'PENDRIVE',
        'features': ['1 chief + 3 senior photographers', '3 cinematographers', '5–6 hours of coverage', '200 specially edited photographs', '200 printed copies', '1 cinematic trailer, approx. 3–5 minutes', '1 edited full film, approx. 60–100 minutes', 'Raw files delivered on a pen drive'],
    },
    {
        'category': 'Outdoor', 'name': 'Afterglow', 'eyebrow': 'Outdoor Photo + Film', 'price': 15999,
        'photographers': 1, 'cinematographers': 1, 'duration': '5 hours',
        'printed': 0, 'print_size': '', 'delivery': 'GOOGLE_DRIVE',
        'features': ['1 chief photographer + 1 cinematographer', '5 hours of coverage', '100 specially edited photographs', '1 cinematic trailer, approx. 2–3 minutes', 'Raw photographs via Google Drive'],
    },
]


TERMS = """1. Agreement and Scope. This Agreement, together with the booking summary, event schedule, invoice, selected package, approved quotation, add-ons and any written amendment accepted by both parties, forms the entire service agreement between the photography/cinematography business identified in the booking documents (the “Studio”) and the Client. If documents conflict, the latest signed written amendment controls, followed by the signed contract and then the invoice/booking summary.

2. Reservation and Slot Confirmation. Website availability is provisional. A date/time is confirmed only after the Studio accepts the booking and the required booking advance has been received and verified. Temporary holds may expire automatically if payment or required information is not completed within the configured hold period.

3. Payments. The Client will pay the amounts by the deadlines shown in the booking, invoice or written payment schedule. Services outside the confirmed scope may be charged at the current or separately agreed rate. The Studio may pause delivery of outstanding work while an overdue balance remains unpaid, subject to applicable law.

4. Cancellation and Rescheduling. Cancellation, refund, transfer and rescheduling treatment will follow the signed booking summary and applicable law, taking into account services already performed, committed third-party costs and reserved capacity. Any change of date, time or venue is subject to availability and written confirmation. Any agreed cancellation amount is intended as a reasonable allocation of loss and not as a penalty.

5. Schedule, Punctuality and Overtime. Coverage begins and ends at the confirmed times. Client or event delays do not automatically extend coverage. Overtime is subject to crew availability and the agreed overtime rate. Material schedule or location changes should be communicated as early as reasonably possible.

6. Client Cooperation. The Client will provide accurate event information, reasonable access, an event-day contact and cooperation needed to perform the services. The Studio is not responsible for compromised coverage caused by restrictions, late arrivals, interference by guests/vendors, inaccurate information, inaccessible areas, inadequate lighting/decor or other conditions outside the Studio’s reasonable control.

7. Venue Rules, Permissions and Safety. The Studio will comply with lawful venue rules and reasonable directions of venue management. Unless expressly included, the Client is responsible for required access permissions, permits and fees. The Studio may pause or terminate coverage where a crew member reasonably believes conditions are unsafe, threatening, abusive or unlawful.

8. Travel, Accommodation and Other Costs. Travel, accommodation, transport, parking, entry fees, crew meals and other expenses are included only when stated in the invoice/booking. Additional approved or reasonably necessary costs may be charged as agreed.

9. Creative Discretion. The Client acknowledges the Studio’s established photographic and cinematic style. Composition, lighting, camera choice, shot selection, colour treatment, retouching, editing, music placement where licensed, sequencing and final creative decisions remain within the Studio’s professional discretion, subject to the agreed deliverables.

10. Capture, Selection and Delivery. The Studio does not guarantee capture or delivery of every person, moment, pose, detail or frame. The Studio selects final deliverables using professional judgment. Original/unedited files or project files are included only when expressly stated. Delivery method, albums, prints and physical media are included only when expressly stated in the booking/invoice/contract.

11. Delivery Window, Revisions and Archiving. Estimated delivery timing is a target and may reasonably change because of event scale, revision requests, force majeure or technical issues. Included revisions, if any, are package-specific. After final delivery, the Client is responsible for maintaining personal backups. The Studio’s archive/retention policy is controlled by the current business policy unless a longer period is stated in writing.

12. Copyright and Client Licence. Except where the signed schedule expressly states otherwise, the parties agree that copyright and related intellectual-property rights in the commissioned photographs, films, edits and other creative works will remain with or be assigned to the Studio to the fullest extent permitted by applicable law. After full payment, the Client receives a non-exclusive, perpetual, worldwide licence for personal use, personal printing and non-commercial sharing. Commercial publication, resale, paid advertising, material alteration, sublicensing or copyright transfer requires separate written permission or licence.

13. Portfolio and Marketing Consent. The Studio may use Client photographs or films for portfolio, website, social media, competitions, advertising, editorial, sample albums and promotional materials only according to the Client’s selected consent level: full permission, selected-content/prior-approval, or private delivery/no promotional use.

14. Force Majeure and Substitute Crew. Neither party is liable for delay or failure caused by events beyond reasonable control, including severe weather, natural disaster, government restriction, major transport disruption, venue closure, serious illness or equipment failure despite reasonable precautions. The Studio may use suitably qualified substitute crew where reasonably necessary. If a material contracted service cannot be provided and no reasonable substitute is available, the parties will agree an appropriate remedy for the affected service.

15. Equipment / Data Loss and Limitation. The Studio will take reasonable professional precautions with equipment and data. If deliverables are permanently lost or materially unusable despite those precautions, remedies will be limited to those permitted by applicable law and the affected service. Nothing in this Agreement excludes liability that cannot lawfully be excluded.

16. Third-Party Services. Licensed music, cloud hosting, couriers, printers, venues and other independent providers may be used. The Studio will use reasonable care in selecting them but cannot guarantee independent third-party availability or policies beyond its control.

17. Dispute Resolution and Governing Law. The parties will first attempt in good faith to resolve any dispute through written discussion. This Agreement is governed by the laws of Bangladesh. The parties may agree to mediation or arbitration where appropriate, without preventing access to a competent court or authority where permitted by law.

18. Notices, Amendments and Severability. Important notices may be sent to the recorded email, phone/WhatsApp or client portal. Material changes must be recorded in writing and accepted by both parties. If any provision is invalid or unenforceable, the remaining provisions continue to the extent permitted by law.

19. Electronic Records and Signatures. The Agreement may be exchanged and stored electronically. The Studio should retain the final signed PDF, signature/acceptance record, timestamps, version history, payment verification records and document hash. Where higher-assurance legal digital signature is required, the parties may use a legally recognised digital-signature provider."""


class Command(BaseCommand):
    help = 'Seed white-label demo content, packages, services, pages, portfolio placeholders and contract template.'

    def handle(self, *args, **options):
        site = SiteSettings.get_solo()
        site.business_name = 'Your Studio'
        site.legal_name = 'Your Studio Photography & Films'
        site.footer_heading = 'Your Studio'
        site.email = 'hello@example.com'
        site.admin_notification_email = 'hello@example.com'
        site.phone = '+880 1700 000000'
        site.whatsapp = '8801700000000'
        site.business_address = 'Your City, Your Country'
        site.invoice_prefix = 'INV'
        site.booking_prefix = 'BK'
        site.facebook_url = 'https://www.facebook.com/'
        site.instagram_url = 'https://www.instagram.com/'
        if not site.business_address:
            site.business_address = 'Your City, Your Country'
        if not site.admin_notification_email:
            site.admin_notification_email = site.email
        site.save()

        # No-code payment methods. Admin can add/edit/disable any future provider from Business Management.
        PaymentMethod.objects.update_or_create(code='bank-transfer', defaults={
            'name':'Demo Bank Transfer','method_type':'BANK','provider_name':site.bank_name or 'YOUR BANK NAME',
            'account_name':site.bank_account_name or 'YOUR BUSINESS NAME','account_number':site.bank_account_number or '0000000000000',
            'branch':site.bank_branch,'routing_number':site.bank_routing_number,
            'instructions':'Transfer the booking advance, then submit the transaction/reference number and optional proof.','active':True,'client_visible':True,'sort_order':1,
        })
        PaymentMethod.objects.update_or_create(code='bkash', defaults={
            'name':'bKash','method_type':'MOBILE','provider_name':'bKash','account_number':'01XXXXXXXXX','instructions':'DEMO PAYMENT METHOD — replace the receiving number and instructions before accepting real payments. Never share PIN or OTP.','active':True,'client_visible':True,'sort_order':2,
        })
        PaymentMethod.objects.update_or_create(code='nagad', defaults={
            'name':'Nagad','method_type':'MOBILE','provider_name':'Nagad','account_number':'01XXXXXXXXX','instructions':'DEMO PAYMENT METHOD — replace the receiving number and instructions before accepting real payments.','active':True,'client_visible':True,'sort_order':3,
        })

        for order, (name, url, label) in enumerate([
            ('Facebook','https://www.facebook.com/','FB'),
            ('Instagram','https://www.instagram.com/','IG'),
        ], 1):
            SocialLink.objects.update_or_create(name=name, defaults={'url':url,'icon_label':label,'active':True,'sort_order':order})

        default_nav=[('Portfolio','/portfolio/'),('Films','/films/'),('Packages','/packages/'),('Services','/services/'),('About','/about/'),('Contact','/contact/')]
        for order,(label,url) in enumerate(default_nav,1):
            NavigationLink.objects.update_or_create(label=label, defaults={'url':url,'location':'HEADER','active':True,'sort_order':order})

        default_pages={
            'HOME':('Demo Wedding Studio','Stories that stay.','Wedding photography and films with a documentary heart and a cinematic eye.'),
            'ABOUT':('About the Studio','A visual team built around story, craft and trust.','This is demo content. Replace it with your studio story, team, approach and philosophy from Business Management → Website Pages.'),
            'SERVICES':('Services','Photography and films for moments, people and industry.','Explore each discipline and choose the service that fits your event or production.'),
            'PACKAGES':('Photo & Film Package','Choose how your story will be remembered.','Choose the coverage that fits your story, then check your date and time against real booking capacity.'),
            'PORTFOLIO':('Portfolio','Real stories. Considered frames.','Demo wedding, event and editorial work. Replace every portfolio image and caption from Business Management.'),
            'FILMS':('Films','Cinematic stories in motion.','Demo films and visual stories. Add your own Vimeo/YouTube links and cover images from Business Management.'),
            'CONTACT':('Contact','Start with the story you want to tell.','For package bookings, check availability. For custom productions or general questions, send us a message.'),
            'FAQ':('FAQ','Questions, answered clearly.','Booking, payment, delivery, privacy and production information.'),
        }
        for key,(eyebrow,title,intro) in default_pages.items():
            page, _ = SitePage.objects.update_or_create(page_key=key, defaults={'eyebrow':eyebrow,'title':title,'intro':intro,'active':True})
            if key == 'HOME':
                page.cta_label = 'Explore Collections'
                page.cta_url = '/packages/'
                page.save(update_fields=['cta_label', 'cta_url', 'updated_at'])

        categories = {}
        for order, name in enumerate(['Photography', 'Photo + Film', 'Premium Cinema', 'Outdoor'], 1):
            categories[name], _ = PackageCategory.objects.update_or_create(
                slug=slugify(name),
                defaults={'name': name, 'sort_order': order, 'active': True},
            )

        for order, row in enumerate(PACKAGE_DATA, 1):
            package, _ = Package.objects.update_or_create(
                slug=slugify(row['name'].replace('’', '')),
                defaults={
                    'category': categories[row['category']],
                    'name': row['name'],
                    'eyebrow': row['eyebrow'],
                    'price': row['price'],
                    'duration_text': row['duration'],
                    'photographers_required': row['photographers'],
                    'cinematographers_required': row['cinematographers'],
                    'album_included': False,
                    'printed_photos_count': row['printed'],
                    'printed_photo_size': row['print_size'],
                    'default_delivery_method': row['delivery'],
                    'featured': row['name'] in {'Keepsake', 'Director’s Cut', 'Legacy', 'Golden Hour'},
                    'active': True,
                    'sort_order': order,
                },
            )
            package.features.all().delete()
            for feature_order, feature in enumerate(row['features'], 1):
                PackageFeature.objects.create(package=package, text=feature, sort_order=feature_order)

        addons = [
            ('Additional Team Member', 'Add one photographer or cinematographer.', 8000, '৳8,000'),
            ('Imported Photo Book', 'Premium printed photo book for selected photographs.', 10000, '৳10,000'),
            ('Drone Footage', 'Subject to weather, venue suitability and necessary permissions.', 15000, '৳15,000'),
            ('Additional Coverage', 'Charged separately for photography or cinematography.', 3000, 'From ৳3,000/hour'),
        ]
        for order, (name, description, price, label) in enumerate(addons, 1):
            Addon.objects.update_or_create(
                name=name,
                defaults={
                    'description': description,
                    'price': price,
                    'price_label': label,
                    'active': True,
                    'sort_order': order,
                },
            )

        services = [
            ('Wedding Photography', 'Editorial, documentary and timeless wedding photography focused on real emotion and refined details.'),
            ('Wedding Films', 'Cinematic wedding trailers and full films crafted around story, atmosphere and sound.'),
            ('Pre & Post Wedding', 'Editorial outdoor portrait sessions designed around light, location and personality.'),
            ('Events', 'Professional photography and film coverage for private and public events.'),
            ('Corporate', 'Brand, team, conference and corporate visual coverage for professional communication.'),
            ('Industrial', 'Safety-aware industrial photography and cinematography for operations, infrastructure and documentation.'),
        ]
        for order, (title, description) in enumerate(services, 1):
            Service.objects.update_or_create(
                slug=slugify(title.replace('&', 'and')),
                defaults={
                    'title': title,
                    'short_description': description,
                    'description': description,
                    'sort_order': order,
                    'active': True,
                },
            )

        faqs = [
            ('How do I reserve a date?', 'Choose a package, check availability, submit your contact details and complete the booking advance. Your booking becomes confirmed after payment verification.'),
            ('Is website availability final?', 'No. Availability is provisional until the booking advance is received and verified. Temporary holds expire automatically.'),
            ('Can packages be customized?', 'Yes. Package inclusions, crew, albums, prints, delivery and add-ons can be adjusted and the final scope is recorded in your invoice and contract.'),
            ('When is the remaining balance due?', 'The exact payment schedule is shown in your booking, invoice and signed contract.'),
            ('How will my files be delivered?', 'Delivery can be set per booking, including Google Drive, Pen Drive, DVD, multiple methods or another written method.'),
            ('Can my photos remain private?', 'Yes. The contract offers portfolio-consent choices, including private delivery/no promotional use.'),
        ]
        for order, (question, answer) in enumerate(faqs, 1):
            FAQ.objects.update_or_create(
                question=question,
                defaults={'answer': answer, 'sort_order': order, 'active': True},
            )

        # Demo testimonials — safe placeholders that make the component visible immediately.
        demo_testimonials = [
            ('Demo Client One', 'Wedding', 'The team made the day feel effortless and the photographs feel timeless.'),
            ('Demo Client Two', 'Reception', 'Beautiful storytelling, calm communication and a film we will keep forever.'),
            ('Demo Client Three', 'Pre-Wedding', 'A polished experience from planning to final delivery. Replace this demo testimonial from Management.'),
        ]
        for name, event_name, quote in demo_testimonials:
            Testimonial.objects.update_or_create(
                client_name=name,
                defaults={'event_name': event_name, 'quote': quote, 'rating': 5, 'featured': True, 'active': True},
            )

        # Demo crew records demonstrate resource-aware availability. Replace/delete them before going live.
        for name, role, seniority in [
            ('Demo Photographer', 'photographer', 'Lead'),
            ('Demo Photographer 2', 'photographer', 'Associate'),
            ('Demo Cinematographer', 'cinematographer', 'Lead'),
        ]:
            CrewMember.objects.update_or_create(name=name, role=role, defaults={'seniority': seniority, 'active': True})

        demo_image_dir = Path(settings.BASE_DIR) / 'static' / 'images' / 'demo'
        demo_portfolio = [
            ('Demo Wedding Story', 'demo-wedding-story', 'wedding', 'A complete demo wedding story. Replace the cover and gallery from Management.', 'demo-1.jpg', True),
            ('Demo Cinematic Film', 'demo-cinematic-film', 'wedding', 'A demo film card with a replaceable video URL and cover image.', 'demo-2.jpg', True),
            ('Demo Pre-Wedding', 'demo-pre-wedding', 'prewedding', 'Editorial demo content for a pre-wedding session.', 'demo-3.jpg', False),
            ('Demo Reception', 'demo-reception', 'event', 'Reception demo content to show the portfolio grid.', 'demo-4.jpg', False),
        ]
        for order, (title, slug, work_type, excerpt, filename, slider) in enumerate(demo_portfolio, 1):
            item, _ = PortfolioItem.objects.update_or_create(
                slug=slug,
                defaults={
                    'title': title, 'work_type': work_type, 'excerpt': excerpt,
                    'description': 'DEMO CONTENT — edit or delete this project from Business Management → Portfolio.',
                    'story': 'Use this area for the couple/event story, creative approach, location notes and narrative copy.',
                    'venue': 'Demo Venue', 'video_url': 'https://www.youtube.com/',
                    'home_slider': slider, 'show_on_home': True, 'featured': True, 'sort_order': order, 'active': True,
                },
            )
            image_path = demo_image_dir / filename
            if image_path.exists() and not item.cover_image:
                with image_path.open('rb') as handle:
                    item.cover_image.save(filename, File(handle), save=True)
            if image_path.exists() and not item.images.exists():
                with image_path.open('rb') as handle:
                    gallery = PortfolioImage(portfolio=item, alt_text=f'{title} demo gallery image', sort_order=1)
                    gallery.image.save('gallery-' + filename, File(handle), save=True)

        for order, (title, slug, subtitle, image_name) in enumerate([
            ('A Demo Wedding Story', 'a-demo-wedding-story', 'Replace this story with a real wedding journal.', 'demo-5.jpg'),
            ('How We Tell a Story', 'how-we-tell-a-story', 'A demo editorial journal entry for your studio.', 'demo-6.jpg'),
        ], 1):
            story, _ = Story.objects.update_or_create(
                slug=slug,
                defaults={
                    'title': title, 'subtitle': subtitle,
                    'body': 'DEMO STORY CONTENT\n\nWrite the full event narrative, planning notes, venue story, photography approach or editorial journal here. This can be edited from Business Management → Stories.',
                    'published_at': timezone.now(), 'active': True,
                },
            )
            image_path = demo_image_dir / image_name
            if image_path.exists() and not story.cover_image:
                with image_path.open('rb') as handle:
                    story.cover_image.save(image_name, File(handle), save=True)

        # Seed every reusable page-block type so the no-code component system is visible on first run.
        about_page = SitePage.objects.get(page_key='ABOUT')
        demo_blocks = [
            ('TEXT', 1, 'Demo Editorial Text', 'Use a text block for your philosophy, approach, process or studio story.', '', '', 'LIGHT', None),
            ('IMAGE', 2, 'Demo Image Feature', 'Upload any feature photograph without editing templates.', '', '', 'CREAM', 'demo-5.jpg'),
            ('SPLIT', 3, 'Demo Image + Text', 'Pair a strong image with copy for an editorial, premium presentation.', 'Explore Packages', '/packages/', 'LIGHT', 'demo-3.jpg'),
            ('QUOTE', 4, '“Your signature statement can live here.”', 'Use quote blocks for brand positioning, testimonials or editorial statements.', '', '', 'DARK', None),
            ('CTA', 5, 'Ready to create your version?', 'Replace the demo identity, packages and content directly from the dashboard.', 'Customize Packages', '/packages/', 'ACCENT', None),
            ('DIVIDER', 6, '', '', '', '', 'LIGHT', None),
            ('MARQUEE', 7, 'WEDDINGS • FILMS • STORIES • MOMENTS', '', '', '', 'CREAM', None),
            ('VIDEO', 8, 'Demo Film Component', 'Paste a YouTube/Vimeo URL or use this block as a film CTA.', 'Watch Film', 'https://www.youtube.com/', 'DARK', None),
        ]
        for block_type, order, title, body, label, url, theme, image_name in demo_blocks:
            block, _ = PageBlock.objects.update_or_create(
                page=about_page, sort_order=order,
                defaults={
                    'block_type': block_type, 'eyebrow': 'DEMO COMPONENT' if title else '',
                    'title': title, 'body': body, 'button_label': label, 'button_url': url,
                    'theme': theme, 'animation': 'REVEAL', 'active': True,
                },
            )
            if image_name:
                image_path = demo_image_dir / image_name
                if image_path.exists() and not block.image:
                    with image_path.open('rb') as handle:
                        block.image.save(image_name, File(handle), save=True)

        ContractTemplate.objects.update_or_create(
            name='Demo Photography & Cinematography Services Agreement',
            version='2026.2',
            defaults={'terms_text': TERMS, 'active': True},
        )

        self.stdout.write(self.style.SUCCESS('White-label demo website data seeded successfully. Open /management/ → Customize Website to replace the demo brand.'))
