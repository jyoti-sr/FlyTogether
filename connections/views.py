from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from journeys.models import Journey
from .forms import ConnectionRequestForm, MessageForm
from .models import ConnectionRequest, Conversation


@login_required
def send_request(request, journey_id):
    journey = get_object_or_404(Journey, pk=journey_id)
    if journey.traveller == request.user:
        messages.error(request, "You cannot send a request for your own journey.")
        return redirect("journeys:search")

    existing = ConnectionRequest.objects.filter(journey=journey, requester=request.user).first()
    if existing:
        messages.info(request, "You have already sent a request for this journey.")
        return redirect("connections:inbox")

    form = ConnectionRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        connection_request = form.save(commit=False)
        connection_request.journey = journey
        connection_request.requester = request.user
        connection_request.save()
        messages.success(request, "Your connection request has been sent.")
        return redirect("connections:inbox")
    return render(request, "connections/send_request.html", {"form": form, "journey": journey})


@login_required
def inbox(request):
    received_requests = ConnectionRequest.objects.select_related("journey", "requester").filter(journey__traveller=request.user)
    sent_requests = ConnectionRequest.objects.select_related("journey").filter(requester=request.user)
    return render(request, "connections/inbox.html", {"received_requests": received_requests, "sent_requests": sent_requests})


@login_required
def respond_to_request(request, request_id, decision):
    connection_request = get_object_or_404(ConnectionRequest.objects.select_related("journey"), pk=request_id)
    if connection_request.journey.traveller != request.user or request.method != "POST":
        raise Http404
    if connection_request.status != ConnectionRequest.Status.PENDING:
        return redirect("connections:inbox")

    if decision == "accept":
        connection_request.status = ConnectionRequest.Status.ACCEPTED
        connection_request.responded_at = timezone.now()
        connection_request.save(update_fields=["status", "responded_at"])
        conversation, _ = Conversation.objects.get_or_create(connection_request=connection_request)
        return redirect("connections:conversation", conversation_id=conversation.id)
    if decision == "decline":
        connection_request.status = ConnectionRequest.Status.DECLINED
        connection_request.responded_at = timezone.now()
        connection_request.save(update_fields=["status", "responded_at"])
    return redirect("connections:inbox")


@login_required
def conversation(request, conversation_id):
    thread = get_object_or_404(Conversation.objects.select_related("connection_request__journey__traveller", "connection_request__requester"), pk=conversation_id)
    connection_request = thread.connection_request
    participants = {connection_request.requester_id, connection_request.journey.traveller_id}
    if request.user.id not in participants or connection_request.status != ConnectionRequest.Status.ACCEPTED:
        raise Http404

    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        message = form.save(commit=False)
        message.conversation = thread
        message.sender = request.user
        message.save()
        return redirect("connections:conversation", conversation_id=thread.id)

    other_user = connection_request.journey.traveller if request.user == connection_request.requester else connection_request.requester
    return render(request, "connections/conversation.html", {"thread": thread, "form": form, "other_user": other_user})
