import hashlib
import io
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from apps.core.models import SiteSettings
from .models import Contract, ContractTemplate, Invoice, InvoiceItem

ESPRESSO = colors.HexColor('#4B2E22')
GOLD = colors.HexColor('#B88A44')
IVORY = colors.HexColor('#FAF7F2')
LINE = colors.HexColor('#D8CBB8')
MUTED = colors.HexColor('#6D625C')
INK = colors.HexColor('#25211E')


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name='StudioTitle',
        parent=styles['Title'],
        fontName='Times-Roman',
        fontSize=19,
        leading=22,
        textColor=ESPRESSO,
        alignment=TA_CENTER,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name='StudioHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=ESPRESSO,
        spaceBefore=7,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name='StudioBody',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=8.3,
        leading=11.2,
        textColor=INK,
        spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name='StudioSmall',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=7.6,
        leading=9.5,
        textColor=MUTED,
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name='StudioRight',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=8.3,
        leading=10.5,
        textColor=INK,
        alignment=TA_RIGHT,
    ))
    return styles


def _base_doc(buffer, title):
    return SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=title,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=13 * mm,
        bottomMargin=15 * mm,
    )


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.35)
    canvas.line(14 * mm, 12 * mm, 196 * mm, 12 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont('Helvetica', 7)
    site = SiteSettings.get_solo()
    canvas.drawString(14 * mm, 8 * mm, site.invoice_footer_note or site.legal_name)
    canvas.drawRightString(196 * mm, 8 * mm, f'Page {doc.page}')
    canvas.restoreState()


def _logo(story):
    site = SiteSettings.get_solo()
    logo = None
    if site.logo_primary:
        try: logo = Path(site.logo_primary.path)
        except Exception: logo = None
    if not logo or not logo.exists():
        logo = Path(settings.BASE_DIR) / 'static' / 'images' / 'demo-studio-logo.png'
    if logo.exists():
        img = Image(str(logo), width=82 * mm, height=24 * mm)
        img.hAlign = 'CENTER'
        story.extend([img, Spacer(1, 3)])


def _info_table(rows, label_width=42 * mm):
    table = Table(rows, colWidths=[label_width, 182 * mm - label_width])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), IVORY),
        ('GRID', (0, 0), (-1, -1), 0.35, LINE),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.2),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return table


def get_time_slot_code(booking):
    """Return 1=morning, 2=day, 3=evening/night using admin-configurable boundaries."""
    site = SiteSettings.get_solo()
    if booking.start_time < site.morning_slot_end:
        return 1
    if booking.start_time < site.day_slot_end:
        return 2
    return 3


def build_invoice_serial(booking, issue_date=None):
    """
    Preferred serial: INVYYYYMMDD-1/2/3 where slot number represents the event time.
    If another invoice already uses that date/slot, append -02, -03... to preserve uniqueness.
    """
    issue_date = issue_date or timezone.localdate()
    slot = get_time_slot_code(booking)
    base = f'{SiteSettings.get_solo().invoice_prefix}{issue_date:%Y%m%d}-{slot}'

    if not Invoice.objects.filter(invoice_no=base).exists():
        return base

    counter = 2
    while Invoice.objects.filter(invoice_no=f'{base}-{counter:02d}').exists():
        counter += 1
    return f'{base}-{counter:02d}'


def booking_event_snapshot(booking):
    events = list(booking.events.order_by('event_date', 'start_time').values(
        'event_type', 'event_date', 'start_time', 'end_time', 'venue', 'city'
    ))
    if not events:
        events = [{
            'event_type': booking.event_type,
            'event_date': booking.event_date,
            'start_time': booking.start_time,
            'end_time': booking.end_time,
            'venue': booking.venue,
            'city': booking.city,
        }]

    clean = []
    for item in events:
        clean.append({
            'event_type': item['event_type'],
            'event_date': item['event_date'].isoformat(),
            'start_time': item['start_time'].strftime('%H:%M'),
            'end_time': item['end_time'].strftime('%H:%M'),
            'venue': item['venue'],
            'city': item.get('city', ''),
        })
    return {'events': clean}


def booking_package_snapshot(booking):
    return {
        'name': booking.package_name_snapshot,
        'category': booking.package_category_snapshot,
        'price': str(booking.package_price_snapshot),
        'photographers': booking.photographers_required_snapshot,
        'cinematographers': booking.cinematographers_required_snapshot,
        'features': booking.package_features_snapshot,
        'album': booking.album_summary,
        'printed_photos': booking.printed_photo_summary,
        'delivery_method': booking.get_delivery_method_display(),
        'delivery_note': booking.delivery_note,
        'estimated_delivery_date': (
            booking.estimated_delivery_date.isoformat() if booking.estimated_delivery_date else ''
        ),
    }


def booking_financial_snapshot(booking):
    return {
        'package_price': str(booking.package_price_snapshot),
        'addons_total': str(booking.addons_total),
        'travel_other_charges': str(booking.travel_other_charges),
        'discount_amount': str(booking.discount_amount),
        'subtotal': str(booking.subtotal),
        'total_amount': str(booking.total_amount),
        'verified_paid': str(booking.verified_paid),
        'balance_due': str(booking.current_due),
        'advance_due': str(booking.advance_due),
    }


def booking_client_snapshot(booking):
    return {
        'name': booking.client.full_name,
        'email': booking.client.email,
        'phone': booking.client.phone,
        'alternative_phone': booking.client.alternative_phone,
        'address': booking.client.address,
    }


def _invoice_snapshot_defaults(booking):
    site = SiteSettings.get_solo()
    return {
        'client_snapshot': booking_client_snapshot(booking),
        'package_name_snapshot': booking.package_name_snapshot,
        'package_category_snapshot': booking.package_category_snapshot,
        'photographers_snapshot': booking.photographers_required_snapshot,
        'cinematographers_snapshot': booking.cinematographers_required_snapshot,
        'album_snapshot': booking.album_summary,
        'printed_photos_snapshot': booking.printed_photo_summary,
        'delivery_method_snapshot': booking.get_delivery_method_display() + (
            f' — {booking.delivery_note}' if booking.delivery_note else ''
        ),
        'estimated_delivery_date_snapshot': booking.estimated_delivery_date,
        'package_features_snapshot': booking.package_features_snapshot,
        'package_price_snapshot': booking.package_price_snapshot,
        'addons_total_snapshot': booking.addons_total,
        'travel_other_charges_snapshot': booking.travel_other_charges,
        'advance_due_snapshot': booking.advance_due,
        'event_snapshot': booking_event_snapshot(booking),
        'terms_snapshot': site.invoice_terms,
        'subtotal': booking.subtotal + booking.addons_total + booking.travel_other_charges,
        'discount': booking.discount_amount,
        'total': booking.total_amount,
        'paid': booking.verified_paid,
        'due': booking.current_due,
    }


def render_invoice_pdf(invoice):
    b = invoice.booking
    client = invoice.client_snapshot or booking_client_snapshot(b)
    s = _styles()
    buf = io.BytesIO()
    doc = _base_doc(buf, invoice.invoice_no)
    story = []
    _logo(story)

    story += [
        Paragraph(SiteSettings.get_solo().invoice_title.upper(), s['StudioTitle']),
        Paragraph(
            f'<b>{invoice.invoice_no}</b> · Booking {b.booking_no}',
            s['StudioSmall'],
        ),
        Spacer(1, 8),
    ]

    events = invoice.event_snapshot.get('events', [])
    primary = events[0] if events else {}
    info = [
        ['Client', client.get('name', b.client.full_name)],
        ['Phone', client.get('phone', b.client.phone)],
        ['Email', client.get('email', b.client.email)],
        ['Event', primary.get('event_type', b.event_type)],
        ['Event date', primary.get('event_date', str(b.event_date))],
        ['Time', f"{primary.get('start_time', b.start_time.strftime('%H:%M'))}–{primary.get('end_time', b.end_time.strftime('%H:%M'))}"],
        ['Venue', primary.get('venue', b.venue)],
    ]
    story += [_info_table(info), Spacer(1, 8)]

    story.append(Paragraph('PACKAGE & DELIVERY DETAILS', s['StudioHeading']))
    package_rows = [
        ['Package', invoice.package_name_snapshot],
        ['Category', invoice.package_category_snapshot or '—'],
        ['Photographers', str(invoice.photographers_snapshot)],
        ['Cinematographers', str(invoice.cinematographers_snapshot)],
        ['Album', invoice.album_snapshot or 'Not included'],
        ['Printed photographs', invoice.printed_photos_snapshot or 'Not included'],
        ['Delivery', invoice.delivery_method_snapshot or 'To be confirmed'],
        ['Estimated delivery', invoice.estimated_delivery_date_snapshot.strftime('%d %B %Y') if invoice.estimated_delivery_date_snapshot else 'As confirmed in writing'],
    ]
    story += [_info_table(package_rows), Spacer(1, 7)]

    if invoice.package_features_snapshot:
        features = '<br/>'.join(f'• {x}' for x in invoice.package_features_snapshot)
        story += [Paragraph('<b>Included services</b>', s['StudioBody']), Paragraph(features, s['StudioBody']), Spacer(1, 5)]

    rows = [['Description', 'Qty', 'Unit price', 'Amount']]
    for item in invoice.items.all():
        rows.append([
            item.description,
            f'{item.quantity:g}',
            f'BDT {item.unit_price:,.0f}',
            f'BDT {item.line_total:,.0f}',
        ])

    rows += [
        ['', '', 'Subtotal', f'BDT {invoice.subtotal:,.0f}'],
        ['', '', 'Discount', f'BDT {invoice.discount:,.0f}'],
        ['', '', 'Total', f'BDT {invoice.total:,.0f}'],
        ['', '', 'Paid', f'BDT {invoice.paid:,.0f}'],
        ['', '', 'Balance due', f'BDT {invoice.due:,.0f}'],
    ]

    table = Table(rows, colWidths=[84 * mm, 18 * mm, 36 * mm, 44 * mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), ESPRESSO),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.35, LINE),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.1),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
        ('FONTNAME', (2, -1), (-1, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (2, -1), (-1, -1), IVORY),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story += [table, Spacer(1, 8)]

    story.append(Paragraph('IMPORTANT TERMS & CONDITIONS', s['StudioHeading']))
    for line in [x.strip() for x in invoice.terms_snapshot.splitlines() if x.strip()]:
        story.append(Paragraph(line, s['StudioBody']))

    story += [
        Spacer(1, 7),
        Paragraph(
            f'This invoice is system-generated from the {SiteSettings.get_solo().business_name} booking record. '
            'The signed contract and latest written amendment control the final service scope.',
            s['StudioSmall'],
        ),
    ]

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


@transaction.atomic
def create_or_refresh_invoice_for_booking(booking):
    """Create the booking's official invoice once, then refresh its draft snapshot/PDF."""
    existing = booking.invoices.exclude(status='VOID').order_by('created_at').first()
    issue_date = existing.issue_date if existing else timezone.localdate()
    invoice_no = existing.invoice_no if existing else build_invoice_serial(booking, issue_date)
    defaults = _invoice_snapshot_defaults(booking)

    if existing:
        invoice = existing
        if invoice.finalized_at:
            return invoice
        for field, value in defaults.items():
            setattr(invoice, field, value)
        invoice.status = 'PAID' if invoice.due == 0 else ('PART_PAID' if invoice.paid else 'ISSUED')
        invoice.save()
        invoice.items.all().delete()
    else:
        invoice = Invoice.objects.create(
            invoice_no=invoice_no,
            booking=booking,
            issue_date=issue_date,
            status='PAID' if defaults['due'] == 0 else ('PART_PAID' if defaults['paid'] else 'ISSUED'),
            **defaults,
        )

    InvoiceItem.objects.create(
        invoice=invoice,
        description=f'{booking.package_name_snapshot} — {booking.package_category_snapshot}',
        quantity=1,
        unit_price=booking.package_price_snapshot,
    )
    for selected in booking.selected_addons.select_related('addon'):
        InvoiceItem.objects.create(
            invoice=invoice,
            description=selected.addon.name,
            quantity=selected.quantity,
            unit_price=selected.unit_price,
        )
    if booking.travel_other_charges:
        InvoiceItem.objects.create(
            invoice=invoice,
            description='Travel / accommodation / other approved charges',
            quantity=1,
            unit_price=booking.travel_other_charges,
        )

    data = render_invoice_pdf(invoice)
    invoice.pdf.save(f'{invoice.invoice_no}.pdf', ContentFile(data), save=True)
    return invoice


def _format_event_lines(event_snapshot):
    rows = []
    for event in event_snapshot.get('events', []):
        rows.append([
            event.get('event_type', ''),
            event.get('event_date', ''),
            event.get('venue', ''),
            f"{event.get('start_time', '')}–{event.get('end_time', '')}",
        ])
    return rows


def render_contract_pdf(contract):
    s = _styles()
    buf = io.BytesIO()
    doc = _base_doc(buf, contract.contract_no)
    story = []
    _logo(story)

    story += [
        Paragraph(SiteSettings.get_solo().contract_title.upper(), s['StudioTitle']),
        Paragraph(
            f'<b>Contract {contract.contract_no}</b> · Invoice {contract.invoice_no_snapshot or "Pending"}',
            s['StudioSmall'],
        ),
        Spacer(1, 8),
    ]

    client = contract.client_snapshot
    story.append(Paragraph('CLIENT & BOOKING', s['StudioHeading']))
    story += [_info_table([
        ['Client', client.get('name', '')],
        ['Phone', client.get('phone', '')],
        ['Email', client.get('email', '')],
        ['Address', client.get('address', '') or '—'],
        ['Booking', contract.booking.booking_no],
        ['Invoice', contract.invoice_no_snapshot or 'Pending'],
    ]), Spacer(1, 7)]

    story.append(Paragraph('EVENT SCHEDULE', s['StudioHeading']))
    event_rows = [['Event', 'Date', 'Venue', 'Time']] + _format_event_lines(contract.event_snapshot)
    event_table = Table(event_rows, colWidths=[42 * mm, 30 * mm, 76 * mm, 34 * mm])
    event_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), ESPRESSO),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.35, LINE),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 7.8),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story += [event_table, Spacer(1, 7)]

    package = contract.package_snapshot
    story.append(Paragraph('PACKAGE, CREW & DELIVERY', s['StudioHeading']))
    package_rows = [
        ['Package', package.get('name', '')],
        ['Category', package.get('category', '')],
        ['Photographers', str(package.get('photographers', 0))],
        ['Cinematographers', str(package.get('cinematographers', 0))],
        ['Album', package.get('album', 'Not included')],
        ['Printed photographs', package.get('printed_photos', 'Not included')],
        ['Delivery', package.get('delivery_method', '') + (f" — {package.get('delivery_note')}" if package.get('delivery_note') else '')],
        ['Estimated delivery', package.get('estimated_delivery_date') or 'As confirmed in writing'],
    ]
    story += [_info_table(package_rows), Spacer(1, 5)]

    if package.get('features'):
        story.append(Paragraph('<b>Confirmed package inclusions</b>', s['StudioBody']))
        story.append(Paragraph('<br/>'.join(f'• {x}' for x in package['features']), s['StudioBody']))

    financial = contract.financial_snapshot
    story.append(Paragraph('FINANCIAL SUMMARY', s['StudioHeading']))
    financial_rows = [
        ['Package price', f"BDT {Decimal(financial.get('package_price', '0')):,.0f}"],
        ['Add-ons', f"BDT {Decimal(financial.get('addons_total', '0')):,.0f}"],
        ['Travel / other', f"BDT {Decimal(financial.get('travel_other_charges', '0')):,.0f}"],
        ['Discount', f"BDT {Decimal(financial.get('discount_amount', '0')):,.0f}"],
        ['Grand total', f"BDT {Decimal(financial.get('total_amount', '0')):,.0f}"],
        ['Verified paid', f"BDT {Decimal(financial.get('verified_paid', '0')):,.0f}"],
        ['Balance due', f"BDT {Decimal(financial.get('balance_due', '0')):,.0f}"],
    ]
    story += [_info_table(financial_rows), Spacer(1, 7)]

    story.append(Paragraph('TERMS & CONDITIONS', s['StudioHeading']))
    for para in [p.strip() for p in contract.terms_snapshot.split('\n\n') if p.strip()]:
        story.append(Paragraph(para.replace('\n', '<br/>'), s['StudioBody']))

    story.append(PageBreak())
    story.append(Paragraph('ACCEPTANCE, CONSENT & AUDIT RECORD', s['StudioHeading']))
    sign = [
        ['Client signed name', contract.client_signed_name or 'Pending'],
        ['Client signed at', contract.client_signed_at.strftime('%d %B %Y, %I:%M %p') if contract.client_signed_at else 'Pending'],
        ['Portfolio consent', contract.client_consent or 'Pending'],
        ['Client IP', contract.client_ip or 'Not recorded'],
        ['Studio signed by', getattr(contract.studio_signed_by, 'email', 'Pending') if contract.studio_signed_by else 'Pending'],
        ['Studio signed at', contract.studio_signed_at.strftime('%d %B %Y, %I:%M %p') if contract.studio_signed_at else 'Pending'],
        ['Document SHA-256', contract.document_hash or 'Generated when PDF is finalized'],
    ]
    story.append(_info_table(sign))
    story += [
        Spacer(1, 8),
        Paragraph(
            'Electronic acceptance records are retained as part of the booking audit trail. '
            'Where higher-assurance digital signature is required, use a legally recognised digital-signature provider.',
            s['StudioSmall'],
        ),
    ]

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


@transaction.atomic
def create_contract_for_booking(booking):
    template = ContractTemplate.objects.filter(active=True).order_by('-created_at').first()
    if not template:
        raise ValueError('No active ContractTemplate. Run seed_studio_platform or create one in management.')

    invoice = create_or_refresh_invoice_for_booking(booking)
    version = booking.contracts.count() + 1
    contract_no = f'{invoice.invoice_no}-{SiteSettings.get_solo().contract_suffix}{version}'

    contract = Contract.objects.create(
        contract_no=contract_no,
        booking=booking,
        invoice=invoice,
        template=template,
        version=version,
        invoice_no_snapshot=invoice.invoice_no,
        client_snapshot=invoice.client_snapshot or booking_client_snapshot(booking),
        event_snapshot=invoice.event_snapshot,
        package_snapshot={
            'name': invoice.package_name_snapshot,
            'category': invoice.package_category_snapshot,
            'price': str(invoice.package_price_snapshot),
            'photographers': invoice.photographers_snapshot,
            'cinematographers': invoice.cinematographers_snapshot,
            'features': invoice.package_features_snapshot,
            'album': invoice.album_snapshot,
            'printed_photos': invoice.printed_photos_snapshot,
            'delivery_method': invoice.delivery_method_snapshot,
            'delivery_note': '',
            'estimated_delivery_date': (
                invoice.estimated_delivery_date_snapshot.isoformat() if invoice.estimated_delivery_date_snapshot else ''
            ),
        },
        financial_snapshot={
            'package_price': str(invoice.package_price_snapshot),
            'addons_total': str(invoice.addons_total_snapshot),
            'travel_other_charges': str(invoice.travel_other_charges_snapshot),
            'discount_amount': str(invoice.discount),
            'subtotal': str(invoice.subtotal),
            'total_amount': str(invoice.total),
            'verified_paid': str(invoice.paid),
            'balance_due': str(invoice.due),
            'advance_due': str(invoice.advance_due_snapshot),
        },
        terms_snapshot=template.terms_text,
    )

    data = render_contract_pdf(contract)
    contract.document_hash = hashlib.sha256(data).hexdigest()
    contract.pdf.save(f'{contract.contract_no}.pdf', ContentFile(data), save=False)
    contract.save(update_fields=['document_hash', 'pdf'])
    return contract


def refresh_contract_pdf(contract):
    """Re-render a not-yet-completed contract without changing its immutable commercial snapshots."""
    data = render_contract_pdf(contract)
    contract.document_hash = hashlib.sha256(data).hexdigest()
    contract.pdf.save(f'{contract.contract_no}.pdf', ContentFile(data), save=False)
    contract.save(update_fields=['document_hash', 'pdf'])
    return contract
