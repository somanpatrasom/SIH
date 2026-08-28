from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.db.models import Avg, Count, Q
from .models import Victim, Interaction, DistressScore, Alert, ChatMessage
from .serializers import (VictimSerializer, InteractionSerializer,
                           DistressScoreSerializer, AlertSerializer, ChatMessageSerializer)
from .ml_engine import analyse_sentiment, detect_emotion, compute_distress_score, chatbot_response


class VictimViewSet(viewsets.ModelViewSet):
    queryset = Victim.objects.all().order_by('-registered_at')
    serializer_class = VictimSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        risk = self.request.query_params.get('risk')
        district = self.request.query_params.get('district')
        state = self.request.query_params.get('state')
        case_type = self.request.query_params.get('case_type')
        if district:
            qs = qs.filter(district__icontains=district)
        if state:
            qs = qs.filter(state__icontains=state)
        if case_type:
            qs = qs.filter(case_type=case_type)
        if risk:
            qs = qs.filter(distress_scores__risk_level=risk).distinct()
        return qs


class InteractionViewSet(viewsets.ModelViewSet):
    queryset = Interaction.objects.all().order_by('-timestamp')
    serializer_class = InteractionSerializer

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        victim_id = data.get('victim')

        try:
            victim = Victim.objects.get(pk=victim_id)
        except Victim.DoesNotExist:
            return Response({'error': 'Victim not found'}, status=404)

        text = data.get('text_response', '')
        sentiment = analyse_sentiment(text)
        emotion = detect_emotion(text)
        voice_stress = float(data.get('voice_stress_score', 0.3))
        engagement = float(data.get('engagement_score', 0.5))

        data['sentiment_score'] = sentiment
        data['emotion_label'] = emotion

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        interaction = serializer.save()

        prev_scores = list(
            DistressScore.objects.filter(victim=victim)
            .order_by('-computed_at')
            .values_list('score', flat=True)[:5]
        )

        result = compute_distress_score(sentiment, voice_stress, engagement, list(prev_scores))

        ds = DistressScore.objects.create(
            victim=victim,
            score=result['score'],
            risk_level=result['risk_level'],
            trend=result['trend'],
            explanation=result['explanation'],
            interaction=interaction,
        )

        if result['risk_level'] in ('high', 'critical'):
            Alert.objects.create(
                victim=victim,
                distress_score=ds,
                risk_level=result['risk_level'],
                message=f"Distress score {result['score']}/100 detected for {victim.name} ({victim.case_id}). Trend: {result['trend']}.",
                recommended_intervention=result['intervention'],
            )

        return Response({
            'interaction': InteractionSerializer(interaction).data,
            'distress': DistressScoreSerializer(ds).data,
        }, status=status.HTTP_201_CREATED)


class DistressScoreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DistressScore.objects.all().order_by('-computed_at')
    serializer_class = DistressScoreSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        victim_id = self.request.query_params.get('victim')
        if victim_id:
            qs = qs.filter(victim_id=victim_id)
        return qs


class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-created_at')
    serializer_class = AlertSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        risk = self.request.query_params.get('risk')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if risk:
            qs = qs.filter(risk_level=risk)
        return qs


@api_view(['POST'])
def chat_endpoint(request):
    victim_id = request.data.get('victim_id')
    message = request.data.get('message', '')

    try:
        victim = Victim.objects.get(pk=victim_id)
    except Victim.DoesNotExist:
        return Response({'error': 'Victim not found'}, status=404)

    ChatMessage.objects.create(victim=victim, sender='user', message=message)

    bot_reply = chatbot_response(message, victim.name, victim.language)
    ChatMessage.objects.create(victim=victim, sender='bot', message=bot_reply)

    sentiment = analyse_sentiment(message)
    emotion = detect_emotion(message)

    return Response({
        'reply': bot_reply,
        'sentiment': sentiment,
        'emotion': emotion,
    })


@api_view(['GET'])
def dashboard_stats(request):
    level = request.query_params.get('level', 'national')
    district = request.query_params.get('district')
    state = request.query_params.get('state')

    victims = Victim.objects.filter(is_active=True)
    if level == 'district' and district:
        victims = victims.filter(district__icontains=district)
    elif level == 'state' and state:
        victims = victims.filter(state__icontains=state)

    total = victims.count()
    critical = victims.filter(distress_scores__risk_level='critical').distinct().count()
    high = victims.filter(distress_scores__risk_level='high').distinct().count()
    medium = victims.filter(distress_scores__risk_level='medium').distinct().count()
    low = victims.filter(distress_scores__risk_level='low').distinct().count()

    open_alerts = Alert.objects.filter(status='open').count()
    case_type_dist = list(victims.values('case_type').annotate(count=Count('id')))

    recent_scores = DistressScore.objects.order_by('-computed_at')[:50]
    avg_score = recent_scores.aggregate(avg=Avg('score'))['avg'] or 0

    return Response({
        'total_victims': total,
        'risk_distribution': {'critical': critical, 'high': high, 'medium': medium, 'low': low},
        'open_alerts': open_alerts,
        'avg_distress_score': round(avg_score, 2),
        'case_type_distribution': case_type_dist,
    })


@api_view(['GET'])
def victim_trend(request, pk):
    scores = DistressScore.objects.filter(victim_id=pk).order_by('computed_at').values(
        'score', 'risk_level', 'trend', 'computed_at', 'explanation'
    )
    return Response(list(scores))


@api_view(['POST'])
def resolve_alert(request, pk):
    try:
        alert = Alert.objects.get(pk=pk)
    except Alert.DoesNotExist:
        return Response({'error': 'Alert not found'}, status=404)
    alert.status = 'resolved'
    alert.resolved_at = timezone.now()
    alert.resolved_by = request.user
    alert.save()
    return Response(AlertSerializer(alert).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({'status': 'ok'})
