from django.db.models import Q

from .models import Conversation, Notification


def notification_context(request):
    if request.user.is_authenticated:
        threads = Conversation.objects.select_related("connection_request__journey", "connection_request__requester", "connection_request__journey__traveller").filter(
            Q(connection_request__requester=request.user) | Q(connection_request__journey__traveller=request.user),
            connection_request__status="accepted",
        )[:8]
        return {"unread_notification_count": Notification.objects.filter(user=request.user, is_read=False).count(), "message_threads": threads}
    return {"unread_notification_count": 0, "message_threads": []}
