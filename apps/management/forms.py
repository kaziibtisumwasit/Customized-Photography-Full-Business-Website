from decimal import Decimal

from django import forms

from apps.bookings.models import (
    Booking,
    BookingEvent,
    BookingAddon,
    CapacityBlock,
    Client,
    CrewMember,
    CrewUnavailability,
    Payment,
)
from apps.contracts.models import ContractTemplate
from apps.core.models import ContactInquiry, FAQ, NavigationLink, PageBlock, PaymentMethod, Service, SitePage, SiteSettings, SocialLink, Testimonial
from apps.packages.models import Addon, Package, PackageCategory, PackageFeature
from apps.portfolio.models import PortfolioImage, PortfolioItem, Story


class ManagementBookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = (
            'event_type', 'event_date', 'start_time', 'end_time', 'venue', 'city', 'guest_count',
            'photographers_required_snapshot', 'cinematographers_required_snapshot',
            'album_included', 'album_details', 'printed_photos_count', 'printed_photo_size',
            'delivery_method', 'delivery_note', 'estimated_delivery_date',
            'package_price_snapshot', 'addons_total', 'travel_other_charges', 'discount_amount',
            'advance_due', 'status', 'message',
        )
        widgets = {
            'event_date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'estimated_delivery_date': forms.DateInput(attrs={'type': 'date'}),
            'delivery_method': forms.RadioSelect,
            'album_included': forms.CheckboxInput,
            'message': forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'End time must be after start time.')
        return cleaned

    def save(self, commit=True):
        booking = super().save(commit=False)
        booking.subtotal = booking.package_price_snapshot
        booking.total_amount = max(
            Decimal('0'),
            booking.package_price_snapshot
            + booking.addons_total
            + booking.travel_other_charges
            - booking.discount_amount,
        )
        booking.balance_due = booking.current_due
        if commit:
            booking.save()
        return booking


class ManagementClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ('full_name', 'email', 'phone', 'alternative_phone', 'address')


class BookingEventForm(forms.ModelForm):
    class Meta:
        model = BookingEvent
        fields = ('event_type', 'event_date', 'start_time', 'end_time', 'venue', 'city', 'sort_order')
        widgets = {
            'event_date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start_time'), cleaned.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'End time must be after start time.')
        return cleaned


class BookingAddonForm(forms.ModelForm):
    class Meta:
        model = BookingAddon
        fields = ('addon', 'quantity', 'unit_price')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['addon'].queryset = Addon.objects.filter(active=True).order_by('sort_order', 'name')
        self.fields['unit_price'].required = False
        self.fields['unit_price'].help_text = 'Leave blank to use the add-on default price.'

    def clean(self):
        cleaned = super().clean()
        addon = cleaned.get('addon')
        unit_price = cleaned.get('unit_price')
        if unit_price is None and addon is not None:
            unit_price = addon.price or Decimal('0')
            cleaned['unit_price'] = unit_price
        if unit_price is not None and unit_price < 0:
            self.add_error('unit_price', 'Unit price cannot be negative.')
        return cleaned


class CrewAssignmentForm(forms.Form):
    crew_member = forms.ModelChoiceField(queryset=CrewMember.objects.none())

    def __init__(self, *args, booking=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = CrewMember.objects.filter(active=True).order_by('role', 'name')
        if booking:
            qs = qs.exclude(assignments__booking=booking)
        self.fields['crew_member'].queryset = qs


class ManagementCrewForm(forms.ModelForm):
    class Meta:
        model = CrewMember
        fields = ('name', 'role', 'seniority', 'phone', 'email', 'active')


class CrewUnavailabilityForm(forms.ModelForm):
    class Meta:
        model = CrewUnavailability
        fields = ('crew_member', 'date', 'start_time', 'end_time', 'note')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }


class CapacityBlockForm(forms.ModelForm):
    class Meta:
        model = CapacityBlock
        fields = ('role', 'date', 'start_time', 'end_time', 'quantity', 'note')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }


class ManagementPackageForm(forms.ModelForm):
    class Meta:
        model = Package
        fields = (
            'category', 'name', 'slug', 'eyebrow', 'short_description', 'description', 'price',
            'duration_text', 'photographers_required', 'cinematographers_required',
            'album_included', 'album_details', 'printed_photos_count', 'printed_photo_size',
            'default_delivery_method', 'delivery_note',
            'cover_image', 'featured', 'active', 'sort_order', 'meta_description',
        )
        widgets = {
            'default_delivery_method': forms.RadioSelect,
            'description': forms.Textarea(attrs={'rows': 5}),
            'short_description': forms.Textarea(attrs={'rows': 2}),
        }


class PackageCategoryForm(forms.ModelForm):
    class Meta:
        model = PackageCategory
        fields = ('name', 'slug', 'sort_order', 'active')


class PackageFeatureForm(forms.ModelForm):
    class Meta:
        model = PackageFeature
        fields = ('text', 'sort_order')


class AddonForm(forms.ModelForm):
    class Meta:
        model = Addon
        fields = ('name', 'description', 'price', 'price_label', 'active', 'sort_order')


class ManagementPortfolioForm(forms.ModelForm):
    class Meta:
        model = PortfolioItem
        fields = '__all__'
        widgets = {'description': forms.Textarea(attrs={'rows': 4}), 'story': forms.Textarea(attrs={'rows': 8})}


class PortfolioImageForm(forms.ModelForm):
    class Meta:
        model = PortfolioImage
        fields = ('image', 'alt_text', 'sort_order')


class StoryForm(forms.ModelForm):
    class Meta:
        model = Story
        fields = ('title', 'slug', 'subtitle', 'body', 'cover_image', 'published_at', 'active')
        widgets = {
            'body': forms.Textarea(attrs={'rows': 12}),
            'published_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = '__all__'
        widgets = {'description': forms.Textarea(attrs={'rows': 10}), 'short_description': forms.Textarea(attrs={'rows': 3})}


class TestimonialForm(forms.ModelForm):
    class Meta:
        model = Testimonial
        fields = '__all__'
        widgets = {'quote': forms.Textarea(attrs={'rows': 5})}


class FAQForm(forms.ModelForm):
    class Meta:
        model = FAQ
        fields = '__all__'
        widgets = {'answer': forms.Textarea(attrs={'rows': 6})}


class ContactInquiryForm(forms.ModelForm):
    class Meta:
        model = ContactInquiry
        fields = ('handled',)


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        exclude = ('updated_at',)
        widgets = {
            'color_background': forms.TextInput(attrs={'type': 'color'}),
            'color_surface': forms.TextInput(attrs={'type': 'color'}),
            'color_text': forms.TextInput(attrs={'type': 'color'}),
            'color_muted': forms.TextInput(attrs={'type': 'color'}),
            'color_accent': forms.TextInput(attrs={'type': 'color'}),
            'color_dark': forms.TextInput(attrs={'type': 'color'}),
            'header_background': forms.TextInput(attrs={'type': 'color'}),
            'header_text_color': forms.TextInput(attrs={'type': 'color'}),
            'footer_background': forms.TextInput(attrs={'type': 'color'}),
            'footer_text_color': forms.TextInput(attrs={'type': 'color'}),
            'business_address': forms.Textarea(attrs={'rows': 3}),
            'footer_description': forms.Textarea(attrs={'rows': 3}),
            'whatsapp_booking_message': forms.Textarea(attrs={'rows': 5}),
            'invoice_terms': forms.Textarea(attrs={'rows': 14}),
            'bkash_to_bank_note': forms.Textarea(attrs={'rows': 4}),
            'morning_slot_end': forms.TimeInput(attrs={'type': 'time'}),
            'day_slot_end': forms.TimeInput(attrs={'type': 'time'}),
        }


class WebsiteCustomizerForm(SiteSettingsForm):
    """The same settings model, presented as a dedicated no-code website control center."""
    pass


class ContractTemplateForm(forms.ModelForm):
    class Meta:
        model = ContractTemplate
        fields = ('name', 'version', 'terms_text', 'active')
        widgets = {'terms_text': forms.Textarea(attrs={'rows': 24})}


class PaymentReviewForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('status', 'note')
        widgets = {'note': forms.Textarea(attrs={'rows': 3})}


class PaymentMethodForm(forms.ModelForm):
    class Meta:
        model = PaymentMethod
        fields = '__all__'
        widgets = {'instructions': forms.Textarea(attrs={'rows': 6})}


class NavigationLinkForm(forms.ModelForm):
    class Meta:
        model = NavigationLink
        fields = '__all__'


class SocialLinkForm(forms.ModelForm):
    class Meta:
        model = SocialLink
        fields = '__all__'


class SitePageForm(forms.ModelForm):
    class Meta:
        model = SitePage
        fields = '__all__'
        widgets = {
            'intro': forms.Textarea(attrs={'rows': 4}),
            'body': forms.Textarea(attrs={'rows': 12}),
            'meta_description': forms.Textarea(attrs={'rows': 3}),
        }


class PageBlockForm(forms.ModelForm):
    class Meta:
        model = PageBlock
        fields = '__all__'
        widgets = {'body': forms.Textarea(attrs={'rows': 8})}
