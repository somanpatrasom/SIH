from django.contrib import admin
from .models import Victim, Interaction, DistressScore, Alert, ChatMessage

@admin.register(Victim)
class VictimAdmin(admin.ModelAdmin):
    list_display = ['case_id', 'name', 'case_type', 'district', 'state', 'registered_at']
    search_fields = ['case_id', 'name', 'district']
    list_filter = ['case_type', 'state', 'registration_channel']

@admin.register(Interaction)
class InteractionAdmin(admin.ModelAdmin):
    list_display = ['victim', 'channel', 'emotion_label', 'sentiment_score', 'timestamp']
    list_filter = ['channel', 'emotion_label']

@admin.register(DistressScore)
class DistressScoreAdmin(admin.ModelAdmin):
    list_display = ['victim', 'score', 'risk_level', 'trend', 'computed_at']
    list_filter = ['risk_level', 'trend']

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['victim', 'risk_level', 'status', 'created_at']
    list_filter = ['risk_level', 'status']

admin.site.register(ChatMessage)
