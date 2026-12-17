import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from .forms import (
    EmailCodeForm,
    JourneyForm,
    MessageForm,
    ProfileForm,
    RegistrationEmailForm,
    RegistrationForm,
)
from .models import (
    ConnectionRequest,
    Conversation,
    EmailVerificationCode,
    Journey,
    Notification,
    UserProfile,
)

logger = logging.getLogger(__name__)

def home(request):
    return render(request, "core/home.html")


def terms(request):
    return render(request, "legal/document.html", {"document": "terms"})


def privacy(request):
    return render(request, "legal/document.html", {"document": "privacy"})


def logout_user(request):
    logout(request)
    return redirect("journeys:home")


def register(request):
    if request.user.is_authenticated:
        return redirect("journeys:home")

    form = RegistrationEmailForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not all([settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD, settings.DEFAULT_FROM_EMAIL]):
            form.add_error(None, "Email delivery is not configured in the current server process. Please restart the server and try again.")
            return render(request, "registration/register_email.html", {"form": form})
        email = form.cleaned_data["email"]
        plain_code = f"{secrets.randbelow(1_000_000):06d}"
        EmailVerificationCode.objects.filter(email=email).delete()
        verification = EmailVerificationCode.objects.create(
            email=email,
            code_hash=make_password(plain_code),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        try:
            send_mail(
                "Your FlyTogether verification code",
                f"Your FlyTogether verification code is {plain_code}. It expires in 10 minutes.",
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=False,
            )
        except Exception as error:
            logger.exception("Brevo could not deliver a registration verification email.")
            verification.delete()
            if settings.DEBUG:
                form.add_error(None, f"Email delivery failed: {error}")
            else:
                form.add_error(None, "We could not send a verification email. Please try again shortly.")
        else:
            request.session["registration_email"] = email
            return redirect("journeys:verify_email")
    return render(request, "registration/register_email.html", {"form": form})


def verify_registration_email(request):
    if request.user.is_authenticated:
        return redirect("journeys:home")
    email = request.session.get("registration_email")
    if not email:
        return redirect("register")

    form = EmailCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        verification = EmailVerificationCode.objects.filter(email=email).first()
        valid = verification and verification.expires_at > timezone.now() and verification.attempts < 5
        if valid and check_password(form.cleaned_data["code"], verification.code_hash):
            verification.delete()
            request.session["verified_registration_email"] = email
            request.session.pop("registration_email", None)
            return redirect("journeys:register_details")
        if verification:
            verification.attempts += 1
            verification.save(update_fields=["attempts"])
        form.add_error("code", "That code is invalid or has expired. Request a new code and try again.")
    return render(request, "registration/verify_email.html", {"form": form, "email": email})


def register_details(request):
    if request.user.is_authenticated:
        return redirect("journeys:home")
    verified_email = request.session.get("verified_registration_email")
    if not verified_email:
        return redirect("register")

    form = RegistrationForm(request.POST or None, verified_email=verified_email)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        request.session.pop("verified_registration_email", None)
        login(request, user)
        return redirect("journeys:home")
    return render(request, "registration/register.html", {"form": form})


@login_required
def create_journey(request):
    form = JourneyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        journey = form.save(commit=False)
        journey.traveller = request.user
        journey.save()
        Notification.objects.create(
            user=request.user,
            text=f"You posted a journey from {journey.departure_city} to {journey.arrival_city}.",
            link="/my-journeys/",
        )
        return redirect("journeys:home")
    return render(request, "journeys/create.html", {"form": form})


def search_journeys(request):
    departure_city = request.GET.get("departure_city", "").strip()
    arrival_city = request.GET.get("arrival_city", "").strip()
    legacy_departure_date = request.GET.get("departure_date", "").strip()
    departure_date_from = request.GET.get("departure_date_from", "").strip() or legacy_departure_date
    departure_date_to = request.GET.get("departure_date_to", "").strip() or legacy_departure_date
    layover_airport = request.GET.get("layover_airport", "").strip()
    layover_terminal = request.GET.get("layover_terminal", "").strip()
    city_required = bool(departure_date_from or departure_date_to) and not departure_city and not arrival_city and not layover_airport
    date_required = not departure_date_from or not departure_date_to
    invalid_date_range = bool(departure_date_from and departure_date_to and departure_date_from > departure_date_to)
    has_search = bool(departure_city or arrival_city or departure_date_from or departure_date_to or layover_airport or layover_terminal)
    journeys = Journey.objects.select_related("traveller", "traveller__profile")
    if city_required or date_required or invalid_date_range:
        journeys = Journey.objects.none()
    elif departure_city:
        journeys = journeys.filter(departure_city__iexact=departure_city)
    if arrival_city:
        journeys = journeys.filter(arrival_city__iexact=arrival_city)
    if layover_airport:
        journeys = journeys.filter(layover_airport__iexact=layover_airport)
    if layover_terminal:
        journeys = journeys.filter(layover_terminal__iexact=layover_terminal)
    if departure_date_from and departure_date_to:
        journeys = journeys.filter(departure_date__range=(departure_date_from, departure_date_to))
    if not has_search:
        journeys = Journey.objects.none()
    page_obj = Paginator(journeys, 30).get_page(request.GET.get("page"))
    return render(request, "journeys/search.html", {"journeys": page_obj, "page_obj": page_obj, "has_search": has_search, "departure_city": departure_city, "arrival_city": arrival_city, "departure_date_from": departure_date_from, "departure_date_to": departure_date_to, "layover_airport": layover_airport, "layover_terminal": layover_terminal, "city_required": city_required, "date_required": date_required, "invalid_date_range": invalid_date_range})

@login_required
@require_POST
def send_request(request, journey_id):
    journey = get_object_or_404(Journey, pk=journey_id)
    if journey.traveller != request.user:
        item, created = ConnectionRequest.objects.get_or_create(journey=journey, requester=request.user)
        if created:
            Notification.objects.create(user=journey.traveller, text=f"{request.user.username} sent you a connection request.", link="/notifications/")
            Notification.objects.create(user=request.user, text=f"You sent a connection request to {journey.traveller.username}.", link="/notifications/")
    return redirect("journeys:notifications")

@login_required
def inbox(request):
    return redirect("journeys:notifications")


@login_required
def my_journeys(request):
    journeys = Journey.objects.filter(traveller=request.user)
    return render(request, "journeys/my_journeys.html", {"journeys": journeys})


@login_required
def edit_journey(request, journey_id):
    journey = get_object_or_404(Journey, pk=journey_id, traveller=request.user)
    form = JourneyForm(request.POST or None, instance=journey)
    if request.method == "POST" and form.is_valid():
        form.save()
        Notification.objects.create(
            user=request.user,
            text=f"You updated your journey from {journey.departure_city} to {journey.arrival_city}.",
            link="/my-journeys/",
        )
        return redirect("journeys:my_journeys")
    return render(request, "journeys/edit_journey.html", {"form": form, "journey": journey})


@login_required
@require_POST
def delete_journey(request, journey_id):
    journey = get_object_or_404(Journey, pk=journey_id, traveller=request.user)
    route = f"{journey.departure_city} to {journey.arrival_city}"
    journey.delete()
    Notification.objects.create(user=request.user, text=f"You deleted your journey from {route}.", link="/my-journeys/")
    return redirect("journeys:my_journeys")

@login_required
def respond_to_request(request, request_id, decision):
    item = get_object_or_404(ConnectionRequest.objects.select_related("journey"), pk=request_id)
    if item.journey.traveller != request.user or request.method != "POST": raise Http404
    if item.status == ConnectionRequest.Status.PENDING and decision == "accept":
        item.status, item.responded_at = ConnectionRequest.Status.ACCEPTED, timezone.now(); item.save(update_fields=["status", "responded_at"])
        thread, _ = Conversation.objects.get_or_create(connection_request=item)
        Notification.objects.create(user=item.requester, text=f"{request.user.username} accepted your connection request.", link=f"/connections/conversation/{thread.id}/")
        Notification.objects.create(user=request.user, text=f"You accepted {item.requester.username}'s connection request.", link="/notifications/")
        return redirect("journeys:conversation", conversation_id=thread.id)
    if item.status == ConnectionRequest.Status.PENDING and decision == "decline":
        item.status, item.responded_at = ConnectionRequest.Status.DECLINED, timezone.now(); item.save(update_fields=["status", "responded_at"])
        Notification.objects.create(user=item.requester, text=f"{request.user.username} declined your connection request.", link="/notifications/")
        Notification.objects.create(user=request.user, text=f"You declined {item.requester.username}'s connection request.", link="/notifications/")
    return redirect("journeys:notifications")

@login_required
@xframe_options_sameorigin
def conversation(request, conversation_id):
    thread = get_object_or_404(Conversation.objects.select_related("connection_request__journey__traveller", "connection_request__requester"), pk=conversation_id)
    item = thread.connection_request
    if request.user.id not in {item.requester_id, item.journey.traveller_id} or item.status != ConnectionRequest.Status.ACCEPTED: raise Http404
    if request.GET.get("drawer") != "1":
        return redirect(f"/?open_chat={conversation_id}")
    other_user = item.journey.traveller if request.user == item.requester else item.requester
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        message = form.save(commit=False); message.conversation, message.sender = thread, request.user; message.save()
        Notification.objects.create(user=other_user, text=f"New message from {request.user.username}.", link=f"/connections/conversation/{thread.id}/")
        Notification.objects.create(user=request.user, text=f"You sent a message to {other_user.username}.", link=f"/connections/conversation/{thread.id}/")
        return redirect(f"/connections/conversation/{thread.id}/?drawer=1")
    return render(request, "connections/conversation_drawer.html", {"thread": thread, "form": form, "other_user": other_user})

@login_required
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, instance=user_profile, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("journeys:profile")
    languages = [language.strip() for language in user_profile.languages.split(",") if language.strip()]
    return render(request, "journeys/profile.html", {
        "form": form,
        "profile": user_profile,
        "languages": languages,
        "edit_mode": request.method == "POST" or request.GET.get("edit") == "1",
    })

@login_required
def notifications(request):
    items = Notification.objects.filter(user=request.user).order_by("-created_at")
    items.update(is_read=True)
    pending_requests = ConnectionRequest.objects.select_related("journey", "requester").filter(
        journey__traveller=request.user,
        status=ConnectionRequest.Status.PENDING,
    )
    return render(request, "journeys/notifications.html", {
        "notifications": items,
        "pending_requests": pending_requests,
    })
