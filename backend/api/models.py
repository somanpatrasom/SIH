from django.db import models
from django.contrib.auth.models import User


CASE_TYPES = [
    ('rape', 'Rape / Gang Rape'),
    ('murder', 'Murder / Grievous Hurt'),
    ('arson', 'Arson'),
    ('caste_violence', 'Caste-Based Violence'),
    ('witness', 'Witness Intimidation'),
    ('sc_st', 'SC/ST Atrocities'),
    ('other', 'Other'),
]

CHANNEL_CHOICES = [
    ('chatbot', 'Chatbot'),
    ('ivrs', 'IVRS'),
    ('sms', 'SMS'),
    ('mobile_app', 'Mobile App'),
    ('web', 'Web Portal'),
    ('helpline', 'Helpline'),
]

RISK_LEVELS = [
    ('low', 'Low'),
    ('medium', 'Medium'),
    ('high', 'High'),
    ('critical', 'Critical'),
]


class Victim(models.Model):
    case_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    age = models.IntegerField()
    gender = models.CharField(max_length=20)
    case_type = models.CharField(max_length=30, choices=CASE_TYPES)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    registration_channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)
    registered_at = models.DateTimeField(auto_now_add=True)
    assigned_counsellor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='cases')
    is_active = models.BooleanField(default=True)
    phone = models.CharField(max_length=15, blank=True)
    language = models.CharField(max_length=30, default='Hindi')

    def __str__(self):
        return f"{self.case_id} - {self.name}"


class Interaction(models.Model):
    victim = models.ForeignKey(Victim, on_delete=models.CASCADE, related_name='interactions')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)
    text_response = models.TextField(blank=True)
    voice_stress_score = models.FloatField(null=True, blank=True)  # 0-1
    sentiment_score = models.FloatField(null=True, blank=True)     # -1 to 1
    emotion_label = models.CharField(max_length=30, blank=True)    # fear, sadness, anger, neutral, etc.
    engagement_score = models.FloatField(null=True, blank=True)    # 0-1
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.victim.case_id} @ {self.timestamp}"


class DistressScore(models.Model):
    victim = models.ForeignKey(Victim, on_delete=models.CASCADE, related_name='distress_scores')
    score = models.FloatField()           # 0-100
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS)
    trend = models.CharField(max_length=20, default='stable')  # improving, worsening, stable
    computed_at = models.DateTimeField(auto_now_add=True)
    explanation = models.TextField(blank=True)
    interaction = models.OneToOneField(Interaction, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.victim.case_id} score={self.score} [{self.risk_level}]"


class Alert(models.Model):
    STATUS_CHOICES = [('open', 'Open'), ('acknowledged', 'Acknowledged'), ('resolved', 'Resolved')]
    victim = models.ForeignKey(Victim, on_delete=models.CASCADE, related_name='alerts')
    distress_score = models.ForeignKey(DistressScore, on_delete=models.CASCADE)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS)
    message = models.TextField()
    recommended_intervention = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"Alert [{self.risk_level}] - {self.victim.case_id}"


class ChatMessage(models.Model):
    victim = models.ForeignKey(Victim, on_delete=models.CASCADE, related_name='chat_messages')
    sender = models.CharField(max_length=10, choices=[('user', 'User'), ('bot', 'Bot')])
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
