import os
import django
import random
from datetime import timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User
from api.models import Victim, Interaction, DistressScore, Alert
from api.ml_engine import analyse_sentiment, detect_emotion, compute_distress_score

# Create superuser
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@sih.gov.in', 'admin123')
    print("Superuser created: admin / admin123")

SAMPLE_VICTIMS = [
    ('SIH-2024-001', 'Priya Sharma', 28, 'Female', 'rape', 'Lucknow', 'Uttar Pradesh', 'chatbot', 'Hindi'),
    ('SIH-2024-002', 'Ramesh Kumar', 45, 'Male', 'caste_violence', 'Nagpur', 'Maharashtra', 'ivrs', 'Marathi'),
    ('SIH-2024-003', 'Sunita Devi', 35, 'Female', 'sc_st', 'Jaipur', 'Rajasthan', 'helpline', 'Hindi'),
    ('SIH-2024-004', 'Arjun Singh', 22, 'Male', 'witness', 'Patna', 'Bihar', 'mobile_app', 'Hindi'),
    ('SIH-2024-005', 'Kavitha R', 30, 'Female', 'murder', 'Chennai', 'Tamil Nadu', 'web', 'Tamil'),
    ('SIH-2024-006', 'Mohammed Iqbal', 40, 'Male', 'arson', 'Hyderabad', 'Telangana', 'sms', 'Telugu'),
    ('SIH-2024-007', 'Geeta Bai', 50, 'Female', 'sc_st', 'Bhopal', 'Madhya Pradesh', 'ivrs', 'Hindi'),
    ('SIH-2024-008', 'Vikram Yadav', 33, 'Male', 'caste_violence', 'Ahmedabad', 'Gujarat', 'chatbot', 'Gujarati'),
]

SAMPLE_TEXTS = [
    ("I am very scared and cannot sleep at night. They keep threatening me.", 0.8, 0.3),
    ("I feel a little better today. The counsellor helped me.", 0.6, 0.7),
    ("Nobody is helping me. I feel completely alone and hopeless.", 0.9, 0.2),
    ("I am worried about my children's safety. Please help.", 0.6, 0.4),
    ("Things are improving slowly. I have some support now.", 0.4, 0.8),
    ("I am terrified. They attacked my house last night.", 0.95, 0.1),
    ("I feel sad but I am managing. Thank you for calling.", 0.5, 0.6),
    ("I cannot go to court. I am too afraid of them.", 0.75, 0.3),
]

for case_id, name, age, gender, case_type, district, state, channel, lang in SAMPLE_VICTIMS:
    victim, created = Victim.objects.get_or_create(
        case_id=case_id,
        defaults=dict(name=name, age=age, gender=gender, case_type=case_type,
                      district=district, state=state, registration_channel=channel,
                      language=lang, phone=f'98{random.randint(10000000, 99999999)}')
    )
    if created:
        prev_scores = []
        for i, (text, voice_stress, engagement) in enumerate(random.sample(SAMPLE_TEXTS, 4)):
            sentiment = analyse_sentiment(text)
            emotion = detect_emotion(text)
            interaction = Interaction.objects.create(
                victim=victim, channel=channel, text_response=text,
                voice_stress_score=voice_stress, sentiment_score=sentiment,
                emotion_label=emotion, engagement_score=engagement,
            )
            result = compute_distress_score(sentiment, voice_stress, engagement, prev_scores)
            ds = DistressScore.objects.create(
                victim=victim, score=result['score'], risk_level=result['risk_level'],
                trend=result['trend'], explanation=result['explanation'], interaction=interaction,
            )
            prev_scores.append(result['score'])
            if result['risk_level'] in ('high', 'critical'):
                Alert.objects.get_or_create(
                    victim=victim, distress_score=ds,
                    defaults=dict(risk_level=result['risk_level'],
                                  message=f"Distress score {result['score']}/100 for {name}.",
                                  recommended_intervention=result['intervention'])
                )

print(f"Seeded {Victim.objects.count()} victims, {Alert.objects.count()} alerts.")
