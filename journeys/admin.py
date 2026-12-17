from django.contrib import admin

from .models import Journey, UserProfile


@admin.register(Journey)
class JourneyAdmin(admin.ModelAdmin):
    list_display = (
        "traveller",
        "departure_city",
        "arrival_city",
        "departure_date",
        "flight_number",
        "share_flight_details_after_acceptance",
    )
    list_filter = ("departure_date", "share_flight_details_after_acceptance")
    search_fields = ("traveller__username", "departure_city", "arrival_city", "flight_number")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "email_verified", "phone_verified", "phone_number")
