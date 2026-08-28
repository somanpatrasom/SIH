from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Victim, Interaction, DistressScore, Alert, ChatMessage


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class VictimSerializer(serializers.ModelSerializer):
    latest_risk = serializers.SerializerMethodField()
    latest_score = serializers.SerializerMethodField()

    class Meta:
        model = Victim
        fields = '__all__'

    def get_latest_risk(self, obj):
        ds = obj.distress_scores.order_by('-computed_at').first()
        return ds.risk_level if ds else 'unknown'

    def get_latest_score(self, obj):
        ds = obj.distress_scores.order_by('-computed_at').first()
        return ds.score if ds else None


class InteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interaction
        fields = '__all__'


class DistressScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = DistressScore
        fields = '__all__'


class AlertSerializer(serializers.ModelSerializer):
    victim_name = serializers.CharField(source='victim.name', read_only=True)
    victim_case_id = serializers.CharField(source='victim.case_id', read_only=True)
    district = serializers.CharField(source='victim.district', read_only=True)
    state = serializers.CharField(source='victim.state', read_only=True)

    class Meta:
        model = Alert
        fields = '__all__'


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = '__all__'
