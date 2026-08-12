from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import RegistrationForm


class ClientLoginView(LoginView):
    template_name = 'accounts/login.html'

    def get_success_url(self):
        # Staff work from the custom frontend management dashboard.
        # Regular clients continue to their client dashboard.
        if self.request.user.is_staff:
            return reverse('management:dashboard')
        return reverse('accounts:dashboard')


class ClientLogoutView(LogoutView):
    pass


def register(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)

        # If this email was used for a guest booking earlier, connect those
        # client records to the newly created account instead of duplicating them.
        from apps.bookings.models import Client
        Client.objects.filter(email__iexact=user.email, user__isnull=True).update(user=user)
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def dashboard(request):
    if request.user.is_staff:
        return redirect('management:dashboard')

    from apps.bookings.models import Booking
    bookings = Booking.objects.filter(client__user=request.user).select_related('package').order_by('-created_at')
    return render(request, 'accounts/dashboard.html', {'bookings': bookings})
