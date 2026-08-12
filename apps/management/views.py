from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.mail import EmailMessage, send_mail
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, FormView, ListView, TemplateView, UpdateView

from apps.bookings.models import (
    Booking,
    BookingCrewAssignment,
    BookingEvent,
    BookingAddon,
    CapacityBlock,
    Client,
    CrewMember,
    CrewUnavailability,
    Payment,
)
from apps.contracts.models import Contract, ContractTemplate, Invoice
from apps.contracts.services import (
    create_contract_for_booking,
    create_or_refresh_invoice_for_booking,
    refresh_contract_pdf,
)
from apps.core.models import ContactInquiry, FAQ, NavigationLink, PageBlock, PaymentMethod, Service, SitePage, SiteSettings, SocialLink, Testimonial
from apps.packages.models import Addon, Package, PackageCategory, PackageFeature
from apps.portfolio.models import PortfolioImage, PortfolioItem, Story
from .forms import (
    AddonForm,
    BookingEventForm,
    BookingAddonForm,
    CapacityBlockForm,
    ContactInquiryForm,
    ContractTemplateForm,
    CrewAssignmentForm,
    CrewUnavailabilityForm,
    FAQForm,
    ManagementBookingForm,
    ManagementClientForm,
    ManagementCrewForm,
    ManagementPackageForm,
    ManagementPortfolioForm,
    PackageCategoryForm,
    PackageFeatureForm,
    PaymentMethodForm,
    NavigationLinkForm,
    SocialLinkForm,
    SitePageForm,
    PageBlockForm,
    PortfolioImageForm,
    ServiceForm,
    SiteSettingsForm,
    WebsiteCustomizerForm,
    StoryForm,
    TestimonialForm,
)


def is_management_user(user):
    return user.is_authenticated and user.is_staff


staff_required = user_passes_test(is_management_user, login_url='accounts:login')


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = 'accounts:login'

    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return HttpResponseForbidden('Management access is restricted to authorized studio staff.')
        return super().handle_no_permission()


def recalculate_booking_finance(booking):
    addon_total = sum((item.line_total for item in booking.selected_addons.all()), Decimal('0'))
    booking.addons_total = addon_total
    booking.subtotal = booking.package_price_snapshot
    booking.total_amount = max(
        Decimal('0'),
        booking.package_price_snapshot + addon_total + booking.travel_other_charges - booking.discount_amount,
    )
    booking.balance_due = booking.current_due
    booking.save(update_fields=['addons_total', 'subtotal', 'total_amount', 'balance_due', 'updated_at'])
    return booking


class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = 'management/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        month_start = today.replace(day=1)
        bookings = Booking.objects.select_related('client', 'package')
        verified_revenue = Payment.objects.filter(
            status='VERIFIED', verified_at__date__gte=month_start
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        context.update({
            'today': today,
            'pending_payments': Payment.objects.filter(status='SUBMITTED').count(),
            'pending_inquiries': ContactInquiry.objects.filter(handled=False).count(),
            'confirmed_count': bookings.filter(status='CONFIRMED', event_date__gte=today).count(),
            'today_events': bookings.filter(status='CONFIRMED', event_date=today).order_by('start_time'),
            'upcoming': bookings.filter(status='CONFIRMED', event_date__gte=today).order_by('event_date', 'start_time')[:8],
            'payment_review_bookings': bookings.filter(status='PAYMENT_REVIEW').count(),
            'month_revenue': verified_revenue,
            'outstanding': sum(
                (b.current_due for b in bookings.filter(status__in=['PAYMENT_REVIEW', 'CONFIRMED'])),
                Decimal('0'),
            ),
            'recent_bookings': bookings.order_by('-created_at')[:8],
            'recent_inquiries': ContactInquiry.objects.order_by('-created_at')[:6],
        })
        return context


class BookingListView(StaffRequiredMixin, ListView):
    template_name = 'management/bookings.html'
    context_object_name = 'bookings'
    paginate_by = 30

    def get_queryset(self):
        qs = Booking.objects.select_related('client', 'package').order_by('-event_date', '-created_at')
        q = self.request.GET.get('q', '').strip()
        status = self.request.GET.get('status', '').strip()
        if q:
            qs = qs.filter(
                Q(booking_no__icontains=q)
                | Q(client__full_name__icontains=q)
                | Q(client__phone__icontains=q)
                | Q(client__email__icontains=q)
                | Q(venue__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs


class BookingDetailView(StaffRequiredMixin, DetailView):
    model = Booking
    template_name = 'management/booking_detail.html'
    context_object_name = 'booking'

    def get_queryset(self):
        return Booking.objects.select_related('client', 'package').prefetch_related(
            'payments', 'contracts', 'invoices', 'crew_assignments__crew_member',
            'events', 'selected_addons__addon'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['crew_form'] = CrewAssignmentForm(booking=self.object)
        context['addon_form'] = BookingAddonForm()
        return context


class BookingUpdateView(StaffRequiredMixin, UpdateView):
    model = Booking
    form_class = ManagementBookingForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:booking_detail', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit {self.object.booking_no}'
        context['page_note'] = (
            'Changes here update the working booking record. Finalized invoices and existing contract '
            'versions keep their original snapshots.'
        )
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Booking updated. Refresh the draft invoice before generating a new contract version.')
        return super().form_valid(form)


class BookingEventCreateView(StaffRequiredMixin, CreateView):
    model = BookingEvent
    form_class = BookingEventForm
    template_name = 'management/form_page.html'

    def dispatch(self, request, *args, **kwargs):
        self.booking = get_object_or_404(Booking, pk=kwargs['booking_pk'])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.booking = self.booking
        messages.success(self.request, 'Event function added to the booking.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('management:booking_detail', args=[self.booking.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Add Event Function · {self.booking.booking_no}'
        context['page_note'] = 'Use this for multi-event bookings such as Holud, Wedding and Reception.'
        return context


class BookingEventUpdateView(StaffRequiredMixin, UpdateView):
    model = BookingEvent
    form_class = BookingEventForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:booking_detail', args=[self.object.booking_id])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Event · {self.object.event_type}'
        return context


@staff_required
def delete_booking_event(request, pk):
    event = get_object_or_404(BookingEvent, pk=pk)
    booking_pk = event.booking_id
    if request.method == 'POST':
        if event.booking.events.count() <= 1:
            messages.error(request, 'A booking must keep at least one event record.')
        else:
            event.delete()
            messages.success(request, 'Event function removed.')
    return redirect('management:booking_detail', pk=booking_pk)


@staff_required
def assign_crew(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        form = CrewAssignmentForm(request.POST, booking=booking)
        if form.is_valid():
            crew = form.cleaned_data['crew_member']
            BookingCrewAssignment.objects.get_or_create(booking=booking, crew_member=crew)
            messages.success(request, f'{crew.name} assigned to {booking.booking_no}.')
        else:
            messages.error(request, 'Please choose an available active crew member.')
    return redirect('management:booking_detail', pk=pk)


@staff_required
def unassign_crew(request, pk):
    assignment = get_object_or_404(BookingCrewAssignment, pk=pk)
    booking_pk = assignment.booking_id
    if request.method == 'POST':
        name = assignment.crew_member.name
        assignment.delete()
        messages.success(request, f'{name} removed from the crew assignment.')
    return redirect('management:booking_detail', pk=booking_pk)


@staff_required
def add_booking_addon(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        form = BookingAddonForm(request.POST)
        if form.is_valid():
            selected = form.save(commit=False)
            selected.booking = booking
            selected.save()
            recalculate_booking_finance(booking)
            messages.success(request, f'{selected.addon.name} added. Refresh the draft invoice to update the document.')
        else:
            messages.error(request, 'Please correct the add-on details.')
    return redirect('management:booking_detail', pk=pk)


@staff_required
def delete_booking_addon(request, pk):
    selected = get_object_or_404(BookingAddon, pk=pk)
    booking = selected.booking
    booking_pk = booking.pk
    if request.method == 'POST':
        selected.delete()
        recalculate_booking_finance(booking)
        messages.success(request, 'Add-on removed. Refresh the draft invoice if one exists.')
    return redirect('management:booking_detail', pk=booking_pk)


@staff_required
def confirm_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.status = 'CONFIRMED'
        booking.confirmed_at = timezone.now()
        booking.save(update_fields=['status', 'confirmed_at', 'updated_at'])
        messages.success(request, f'{booking.booking_no} confirmed.')
    return redirect('management:booking_detail', pk=pk)


@staff_required
def complete_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.status = 'COMPLETED'
        booking.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'{booking.booking_no} marked completed.')
    return redirect('management:booking_detail', pk=pk)


@staff_required
def generate_invoice(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    invoice = create_or_refresh_invoice_for_booking(booking)
    messages.success(request, f'Invoice {invoice.invoice_no} generated.')
    return redirect('management:invoice_detail', pk=invoice.pk)


@staff_required
def generate_contract(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    contract = create_contract_for_booking(booking)
    messages.success(
        request,
        f'Contract {contract.contract_no} generated and linked to invoice {contract.invoice_no_snapshot}.',
    )
    return redirect('management:contract_detail', pk=contract.pk)


class CalendarView(StaffRequiredMixin, TemplateView):
    template_name = 'management/calendar.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        start = today - timedelta(days=7)
        end = today + timedelta(days=120)
        context['bookings'] = Booking.objects.select_related('client').filter(
            event_date__range=(start, end),
            status__in=['HELD', 'PAYMENT_REVIEW', 'CONFIRMED'],
        ).order_by('event_date', 'start_time')
        return context


class ResourceCalendarView(StaffRequiredMixin, TemplateView):
    template_name = 'management/resources.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        context['unavailability'] = CrewUnavailability.objects.select_related('crew_member').filter(
            date__gte=today - timedelta(days=7)
        ).order_by('date', 'start_time')[:100]
        context['capacity_blocks'] = CapacityBlock.objects.filter(
            date__gte=today - timedelta(days=7)
        ).order_by('date', 'start_time')[:100]
        return context


class CrewUnavailabilityCreateView(StaffRequiredMixin, CreateView):
    model = CrewUnavailability
    form_class = CrewUnavailabilityForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:resources')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Block Crew Availability'
        return context


class CrewUnavailabilityUpdateView(StaffRequiredMixin, UpdateView):
    model = CrewUnavailability
    form_class = CrewUnavailabilityForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:resources')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Edit Crew Unavailability'
        return context


class CapacityBlockCreateView(StaffRequiredMixin, CreateView):
    model = CapacityBlock
    form_class = CapacityBlockForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:resources')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Capacity Block'
        context['page_note'] = 'Use when equipment, travel or operational limits reduce how many crews can be booked.'
        return context


class CapacityBlockUpdateView(StaffRequiredMixin, UpdateView):
    model = CapacityBlock
    form_class = CapacityBlockForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:resources')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Edit Capacity Block'
        return context


class PaymentListView(StaffRequiredMixin, ListView):
    model = Payment
    template_name = 'management/payments.html'
    context_object_name = 'payments'
    paginate_by = 30

    def get_queryset(self):
        qs = Payment.objects.select_related('booking__client', 'verified_by').order_by('-submitted_at')
        status = self.request.GET.get('status', '').strip()
        if status:
            qs = qs.filter(status=status)
        return qs


class PaymentDetailView(StaffRequiredMixin, DetailView):
    model = Payment
    template_name = 'management/payment_detail.html'
    context_object_name = 'payment'

    def get_queryset(self):
        return Payment.objects.select_related('booking__client', 'verified_by')


@staff_required
@transaction.atomic
def verify_payment(request, pk):
    payment = get_object_or_404(Payment.objects.select_for_update(), pk=pk)
    if request.method == 'POST':
        payment.status = 'VERIFIED'
        payment.verified_at = timezone.now()
        payment.verified_by = request.user
        payment.save(update_fields=['status', 'verified_at', 'verified_by'])

        booking = payment.booking
        booking.balance_due = booking.current_due
        if booking.status in {'HELD', 'PAYMENT_REVIEW'}:
            booking.status = 'CONFIRMED'
            booking.confirmed_at = timezone.now()
        booking.save(update_fields=['balance_due', 'status', 'confirmed_at', 'updated_at'])
        draft_invoice = booking.invoices.exclude(status='VOID').order_by('created_at').first()
        if draft_invoice and not draft_invoice.finalized_at:
            create_or_refresh_invoice_for_booking(booking)
        site = SiteSettings.get_solo()
        send_mail(
            f'Booking confirmed — {booking.booking_no}',
            f'Your payment has been verified and your {booking.package_name_snapshot} booking is confirmed for {booking.event_date:%d %B %Y}.',
            site.from_email,
            [booking.client.email],
            fail_silently=True,
        )
        messages.success(request, f'Payment verified. {booking.booking_no} is confirmed.')
    return redirect('management:payment_detail', pk=pk)


@staff_required
def reject_payment(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == 'POST':
        payment.status = 'REJECTED'
        payment.verified_at = timezone.now()
        payment.verified_by = request.user
        payment.save(update_fields=['status', 'verified_at', 'verified_by'])
        site = SiteSettings.get_solo()
        payment.booking.status = 'HELD'
        payment.booking.hold_expires_at = timezone.now() + timedelta(minutes=site.booking_hold_minutes)
        payment.booking.save(update_fields=['status', 'hold_expires_at', 'updated_at'])
        messages.warning(request, 'Payment rejected. A fresh temporary hold was created for the client.')
    return redirect('management:payment_detail', pk=pk)


class InvoiceListView(StaffRequiredMixin, ListView):
    model = Invoice
    template_name = 'management/invoices.html'
    context_object_name = 'invoices'
    paginate_by = 30

    def get_queryset(self):
        return Invoice.objects.select_related('booking__client').order_by('-issue_date', '-created_at')


class InvoiceDetailView(StaffRequiredMixin, DetailView):
    model = Invoice
    template_name = 'management/invoice_detail.html'
    context_object_name = 'invoice'

    def get_queryset(self):
        return Invoice.objects.select_related('booking__client').prefetch_related('items')


@staff_required
def refresh_invoice(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if invoice.finalized_at:
        messages.error(request, 'This invoice is finalized. Use a new amendment/version rather than altering the locked record.')
    else:
        create_or_refresh_invoice_for_booking(invoice.booking)
        messages.success(request, f'{invoice.invoice_no} refreshed from the booking.')
    return redirect('management:invoice_detail', pk=pk)


@staff_required
def finalize_invoice(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST' and not invoice.finalized_at:
        invoice.finalized_at = timezone.now()
        invoice.save(update_fields=['finalized_at', 'updated_at'])
        messages.success(request, f'{invoice.invoice_no} finalized and locked.')
    return redirect('management:invoice_detail', pk=pk)


@staff_required
def email_invoice(request, pk):
    invoice = get_object_or_404(Invoice.objects.select_related('booking__client'), pk=pk)
    if request.method == 'POST':
        client = invoice.booking.client
        site = SiteSettings.get_solo()
        email = EmailMessage(
            subject=f'{site.business_name} invoice — {invoice.invoice_no}',
            body=(f'Hello {client.full_name},\n\nPlease find your {site.business_name} invoice {invoice.invoice_no} for booking {invoice.booking.booking_no}. '
                  f'Total: BDT {invoice.total}. Paid: BDT {invoice.paid}. Balance due: BDT {invoice.due}.\n\nThank you,\n{site.legal_name}'),
            from_email=site.from_email, to=[client.email],
        )
        if invoice.pdf:
            try:
                invoice.pdf.open('rb')
                email.attach(f'{invoice.invoice_no}.pdf', invoice.pdf.read(), 'application/pdf')
            finally:
                try: invoice.pdf.close()
                except Exception: pass
        email.send(fail_silently=True)
        messages.success(request, f'Invoice {invoice.invoice_no} emailed to {client.email}.')
    return redirect('management:invoice_detail', pk=pk)


class ContractListView(StaffRequiredMixin, ListView):
    model = Contract
    template_name = 'management/contracts.html'
    context_object_name = 'contracts'
    paginate_by = 30

    def get_queryset(self):
        return Contract.objects.select_related('booking__client', 'invoice', 'studio_signed_by').order_by('-created_at')


class ContractDetailView(StaffRequiredMixin, DetailView):
    model = Contract
    template_name = 'management/contract_detail.html'
    context_object_name = 'contract'

    def get_queryset(self):
        return Contract.objects.select_related('booking__client', 'invoice', 'studio_signed_by')


@staff_required
def send_contract(request, pk):
    contract = get_object_or_404(Contract.objects.select_related('booking__client'), pk=pk)
    if request.method == 'POST':
        contract.status = 'SENT'
        contract.save(update_fields=['status'])
        client = contract.booking.client
        signing_url = request.build_absolute_uri(reverse('contracts:detail', args=[contract.public_token]))
        site = SiteSettings.get_solo()
        email = EmailMessage(
            subject=f'{site.business_name} contract — {contract.contract_no}',
            body=(f'Hello {client.full_name},\n\nYour photography & cinematography service agreement is ready.\n'
                  f'Contract: {contract.contract_no}\nInvoice: {contract.invoice_no_snapshot}\n\n'
                  f'Review and sign securely here: {signing_url}\n\nThank you,\n{site.legal_name}'),
            from_email=site.from_email, to=[client.email],
        )
        if contract.pdf:
            try:
                contract.pdf.open('rb')
                email.attach(f'{contract.contract_no}.pdf', contract.pdf.read(), 'application/pdf')
            finally:
                try: contract.pdf.close()
                except Exception: pass
        email.send(fail_silently=True)
        messages.success(request, f'Contract sent to {client.email} with the secure signing link.')
    return redirect('management:contract_detail', pk=pk)


@staff_required
def countersign_contract(request, pk):
    contract = get_object_or_404(Contract, pk=pk)
    if request.method == 'POST':
        if not contract.client_signed_at:
            messages.error(request, 'Client must sign before the Studio countersigns.')
        else:
            contract.studio_signed_by = request.user
            contract.studio_signed_at = timezone.now()
            contract.status = 'COMPLETED'
            contract.save(update_fields=['studio_signed_by', 'studio_signed_at', 'status'])
            refresh_contract_pdf(contract)
            messages.success(request, 'Contract countersigned and final PDF refreshed.')
    return redirect('management:contract_detail', pk=pk)


class ClientListView(StaffRequiredMixin, ListView):
    model = Client
    template_name = 'management/clients.html'
    context_object_name = 'clients'
    paginate_by = 40

    def get_queryset(self):
        qs = Client.objects.order_by('-created_at')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q))
        return qs


class ClientDetailView(StaffRequiredMixin, DetailView):
    model = Client
    template_name = 'management/client_detail.html'
    context_object_name = 'client'

    def get_queryset(self):
        return Client.objects.prefetch_related('bookings')


class ClientUpdateView(StaffRequiredMixin, UpdateView):
    model = Client
    form_class = ManagementClientForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:client_detail', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Client · {self.object.full_name}'
        return context


class CrewListView(StaffRequiredMixin, ListView):
    model = CrewMember
    template_name = 'management/crew.html'
    context_object_name = 'crew_members'


class CrewCreateView(StaffRequiredMixin, CreateView):
    model = CrewMember
    form_class = ManagementCrewForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:crew')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Crew Member'
        return context


class CrewUpdateView(StaffRequiredMixin, UpdateView):
    model = CrewMember
    form_class = ManagementCrewForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:crew')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit {self.object.name}'
        return context


class PackageListView(StaffRequiredMixin, ListView):
    model = Package
    template_name = 'management/packages.html'
    context_object_name = 'packages'

    def get_queryset(self):
        return Package.objects.select_related('category').order_by('category__sort_order', 'sort_order')


class PackageCreateView(StaffRequiredMixin, CreateView):
    model = Package
    form_class = ManagementPackageForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:packages')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Package'
        return context


class PackageUpdateView(StaffRequiredMixin, UpdateView):
    model = Package
    form_class = ManagementPackageForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:package_features', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit {self.object.name}'
        context['page_note'] = 'After saving, manage the individual package inclusions/features on the next screen.'
        return context


class PackageCategoryListView(StaffRequiredMixin, ListView):
    model = PackageCategory
    template_name = 'management/categories.html'
    context_object_name = 'categories'


class PackageCategoryCreateView(StaffRequiredMixin, CreateView):
    model = PackageCategory
    form_class = PackageCategoryForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:categories')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Package Category'
        return context


class PackageCategoryUpdateView(StaffRequiredMixin, UpdateView):
    model = PackageCategory
    form_class = PackageCategoryForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:categories')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Category · {self.object.name}'
        return context


class PackageFeatureView(StaffRequiredMixin, TemplateView):
    template_name = 'management/package_features.html'

    def dispatch(self, request, *args, **kwargs):
        self.package = get_object_or_404(Package, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['package'] = self.package
        context['features'] = self.package.features.all()
        context['form'] = PackageFeatureForm()
        return context

    def post(self, request, *args, **kwargs):
        form = PackageFeatureForm(request.POST)
        if form.is_valid():
            feature = form.save(commit=False)
            feature.package = self.package
            feature.save()
            messages.success(request, 'Package inclusion added.')
        else:
            messages.error(request, 'Please correct the package feature form.')
        return redirect('management:package_features', pk=self.package.pk)


@staff_required
def delete_package_feature(request, pk):
    feature = get_object_or_404(PackageFeature, pk=pk)
    package_pk = feature.package_id
    if request.method == 'POST':
        feature.delete()
        messages.success(request, 'Package inclusion removed.')
    return redirect('management:package_features', pk=package_pk)


class AddonListView(StaffRequiredMixin, ListView):
    model = Addon
    template_name = 'management/addons.html'
    context_object_name = 'addons'


class AddonCreateView(StaffRequiredMixin, CreateView):
    model = Addon
    form_class = AddonForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:addons')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Optional Service / Add-on'
        return context


class AddonUpdateView(StaffRequiredMixin, UpdateView):
    model = Addon
    form_class = AddonForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:addons')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Add-on · {self.object.name}'
        return context


class PortfolioListView(StaffRequiredMixin, ListView):
    model = PortfolioItem
    template_name = 'management/portfolio.html'
    context_object_name = 'portfolio_items'


class PortfolioCreateView(StaffRequiredMixin, CreateView):
    model = PortfolioItem
    form_class = ManagementPortfolioForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:portfolio_images', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Portfolio Story'
        context['page_note'] = 'Use Home Slider for hero images and Show on Home for the clean portfolio grid.'
        return context


class PortfolioUpdateView(StaffRequiredMixin, UpdateView):
    model = PortfolioItem
    form_class = ManagementPortfolioForm
    template_name = 'management/form_page.html'

    def get_success_url(self):
        return reverse('management:portfolio_images', args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit {self.object.title}'
        context['page_note'] = 'After saving, manage gallery photographs on the next screen.'
        return context


class PortfolioImagesView(StaffRequiredMixin, TemplateView):
    template_name = 'management/portfolio_images.html'

    def dispatch(self, request, *args, **kwargs):
        self.portfolio = get_object_or_404(PortfolioItem, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['portfolio'] = self.portfolio
        context['images'] = self.portfolio.images.all()
        context['form'] = PortfolioImageForm()
        return context

    def post(self, request, *args, **kwargs):
        form = PortfolioImageForm(request.POST, request.FILES)
        if form.is_valid():
            image = form.save(commit=False)
            image.portfolio = self.portfolio
            image.save()
            messages.success(request, 'Gallery photograph uploaded.')
        else:
            messages.error(request, 'Please correct the gallery image form.')
        return redirect('management:portfolio_images', pk=self.portfolio.pk)


@staff_required
def delete_portfolio_image(request, pk):
    image = get_object_or_404(PortfolioImage, pk=pk)
    portfolio_pk = image.portfolio_id
    if request.method == 'POST':
        image.delete()
        messages.success(request, 'Gallery photograph removed.')
    return redirect('management:portfolio_images', pk=portfolio_pk)


class StoryListView(StaffRequiredMixin, ListView):
    model = Story
    template_name = 'management/stories.html'
    context_object_name = 'stories'


class StoryCreateView(StaffRequiredMixin, CreateView):
    model = Story
    form_class = StoryForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:stories')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Journal Story'
        return context


class StoryUpdateView(StaffRequiredMixin, UpdateView):
    model = Story
    form_class = StoryForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:stories')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Story · {self.object.title}'
        return context


class InquiryListView(StaffRequiredMixin, ListView):
    model = ContactInquiry
    template_name = 'management/inquiries.html'
    context_object_name = 'inquiries'
    paginate_by = 40

    def get_queryset(self):
        qs = ContactInquiry.objects.order_by('-created_at')
        state = self.request.GET.get('state', '').strip()
        if state == 'open':
            qs = qs.filter(handled=False)
        elif state == 'handled':
            qs = qs.filter(handled=True)
        return qs


class InquiryDetailView(StaffRequiredMixin, DetailView):
    model = ContactInquiry
    template_name = 'management/inquiry_detail.html'
    context_object_name = 'inquiry'


@staff_required
def mark_inquiry_handled(request, pk):
    inquiry = get_object_or_404(ContactInquiry, pk=pk)
    if request.method == 'POST':
        inquiry.handled = True
        inquiry.save(update_fields=['handled'])
        messages.success(request, 'Inquiry marked handled.')
    return redirect('management:inquiry_detail', pk=pk)


class ServiceListView(StaffRequiredMixin, ListView):
    model = Service
    template_name = 'management/services.html'
    context_object_name = 'services'


class ServiceCreateView(StaffRequiredMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:services')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Service Page'
        return context


class ServiceUpdateView(StaffRequiredMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:services')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Service · {self.object.title}'
        return context


class TestimonialListView(StaffRequiredMixin, ListView):
    model = Testimonial
    template_name = 'management/testimonials.html'
    context_object_name = 'testimonials'


class TestimonialCreateView(StaffRequiredMixin, CreateView):
    model = Testimonial
    form_class = TestimonialForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:testimonials')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add Testimonial'
        return context


class TestimonialUpdateView(StaffRequiredMixin, UpdateView):
    model = Testimonial
    form_class = TestimonialForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:testimonials')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Testimonial · {self.object.client_name}'
        return context


class FAQListView(StaffRequiredMixin, ListView):
    model = FAQ
    template_name = 'management/faqs.html'
    context_object_name = 'faqs'


class FAQCreateView(StaffRequiredMixin, CreateView):
    model = FAQ
    form_class = FAQForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:faqs')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Add FAQ'
        return context


class FAQUpdateView(StaffRequiredMixin, UpdateView):
    model = FAQ
    form_class = FAQForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:faqs')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Edit FAQ'
        return context


class WebsiteCustomizerView(StaffRequiredMixin, UpdateView):
    model = SiteSettings
    form_class = WebsiteCustomizerForm
    template_name = 'management/customize_website.html'
    success_url = reverse_lazy('management:customize_website')

    def get_object(self, queryset=None):
        return SiteSettings.get_solo()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'pages_count': SitePage.objects.count(),
            'blocks_count': PageBlock.objects.count(),
            'portfolio_count': PortfolioItem.objects.count(),
            'packages_count': Package.objects.count(),
            'payment_methods_count': PaymentMethod.objects.count(),
            'navigation_count': NavigationLink.objects.count(),
            'social_count': SocialLink.objects.count(),
        })
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Website design and global content settings saved.')
        return super().form_valid(form)


class SettingsUpdateView(StaffRequiredMixin, UpdateView):
    model = SiteSettings
    form_class = SiteSettingsForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:settings')

    def get_object(self, queryset=None):
        return SiteSettings.get_solo()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Business & Website Settings'
        context['page_note'] = (
            'Brand logos, colors, animation, invoice identity/terms, booking capacity, delivery defaults, '
            'contact details and global website settings are controlled here. Payment accounts are managed under Payment Methods.'
        )
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Settings saved.')
        return super().form_valid(form)


class ContractTemplateView(StaffRequiredMixin, FormView):
    template_name = 'management/form_page.html'
    form_class = ContractTemplateForm
    success_url = reverse_lazy('management:contract_template')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = ContractTemplate.objects.filter(active=True).order_by('-created_at').first()
        return kwargs

    def form_valid(self, form):
        ContractTemplate.objects.update(active=False)
        template = form.save(commit=False)
        template.pk = None
        template.active = True
        template.save()
        messages.success(
            self.request,
            'A new contract template version was created. Previously generated contracts remain unchanged.',
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Contract Template'
        context['page_note'] = 'Saving creates a new active version; previously generated contracts retain their terms snapshot.'
        return context


class PaymentMethodListView(StaffRequiredMixin, ListView):
    model = PaymentMethod
    template_name = 'management/payment_methods.html'
    context_object_name = 'payment_methods'

class PaymentMethodCreateView(StaffRequiredMixin, CreateView):
    model = PaymentMethod
    form_class = PaymentMethodForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:payment_methods')
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs); context['page_title'] = 'Add Payment Method'; context['page_note'] = 'Add bKash, Nagad, bank accounts, payment gateways or any future method without editing code.'; return context

class PaymentMethodUpdateView(StaffRequiredMixin, UpdateView):
    model = PaymentMethod
    form_class = PaymentMethodForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:payment_methods')
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs); context['page_title'] = f'Edit Payment Method · {self.object.name}'; return context

class NavigationLinkListView(StaffRequiredMixin, ListView):
    model = NavigationLink
    template_name = 'management/navigation_links.html'
    context_object_name = 'links'

class NavigationLinkCreateView(StaffRequiredMixin, CreateView):
    model = NavigationLink
    form_class = NavigationLinkForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:navigation_links')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']='Add Navigation Link'; return context

class NavigationLinkUpdateView(StaffRequiredMixin, UpdateView):
    model = NavigationLink
    form_class = NavigationLinkForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:navigation_links')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']=f'Edit Navigation · {self.object.label}'; return context

class SocialLinkListView(StaffRequiredMixin, ListView):
    model = SocialLink
    template_name = 'management/social_links.html'
    context_object_name = 'links'

class SocialLinkCreateView(StaffRequiredMixin, CreateView):
    model = SocialLink
    form_class = SocialLinkForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:social_links')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']='Add Social / Contact Link'; return context

class SocialLinkUpdateView(StaffRequiredMixin, UpdateView):
    model = SocialLink
    form_class = SocialLinkForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:social_links')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']=f'Edit Social Link · {self.object.name}'; return context

class SitePageListView(StaffRequiredMixin, ListView):
    model = SitePage
    template_name = 'management/site_pages.html'
    context_object_name = 'pages'

class SitePageCreateView(StaffRequiredMixin, CreateView):
    model = SitePage
    form_class = SitePageForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:site_pages')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']='Add Editable Website Page'; return context

class SitePageUpdateView(StaffRequiredMixin, UpdateView):
    model = SitePage
    form_class = SitePageForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:site_pages')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']=f'Edit Page · {self.object.get_page_key_display()}'; return context


class PageBlockListView(StaffRequiredMixin, ListView):
    model = PageBlock
    template_name = 'management/page_blocks.html'
    context_object_name = 'blocks'
    def get_queryset(self):
        return PageBlock.objects.select_related('page').order_by('page__page_key','sort_order','id')

class PageBlockCreateView(StaffRequiredMixin, CreateView):
    model = PageBlock
    form_class = PageBlockForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:page_blocks')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']='Add Website Component'; context['page_note']='Add an editorial text, image feature, split section, quote or CTA to any managed page.'; return context

class PageBlockUpdateView(StaffRequiredMixin, UpdateView):
    model = PageBlock
    form_class = PageBlockForm
    template_name = 'management/form_page.html'
    success_url = reverse_lazy('management:page_blocks')
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs); context['page_title']=f'Edit Component · {self.object.title or self.object.get_block_type_display()}'; return context
