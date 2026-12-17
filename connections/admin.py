from django.contrib import admin

from .models import ConnectionRequest, Conversation, Message

admin.site.register(ConnectionRequest)
admin.site.register(Conversation)
admin.site.register(Message)
