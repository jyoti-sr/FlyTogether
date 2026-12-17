from django.urls import path

from . import views

app_name = "connections"
urlpatterns = [
    path("send/<int:journey_id>/", views.send_request, name="send"),
    path("requests/", views.inbox, name="inbox"),
    path("request/<int:request_id>/<str:decision>/", views.respond_to_request, name="respond"),
    path("conversation/<int:conversation_id>/", views.conversation, name="conversation"),
]
