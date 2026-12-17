from django.urls import path

from . import views

app_name = "journeys"
urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/register/verify/", views.verify_registration_email, name="verify_email"),
    path("accounts/register/details/", views.register_details, name="register_details"),
    path("terms/", views.terms, name="terms"),
    path("privacy/", views.privacy, name="privacy"),
    path("post/", views.create_journey, name="create"),
    path("my-journeys/", views.my_journeys, name="my_journeys"),
    path("my-journeys/<int:journey_id>/edit/", views.edit_journey, name="edit_journey"),
    path("my-journeys/<int:journey_id>/delete/", views.delete_journey, name="delete_journey"),
    path("search/", views.search_journeys, name="search"),
    path("connections/send/<int:journey_id>/", views.send_request, name="send"),
    path("connections/requests/", views.inbox, name="inbox"),
    path("connections/request/<int:request_id>/<str:decision>/", views.respond_to_request, name="respond"),
    path("connections/conversation/<int:conversation_id>/", views.conversation, name="conversation"),
    path("profile/", views.profile, name="profile"),
    path("notifications/", views.notifications, name="notifications"),
]
