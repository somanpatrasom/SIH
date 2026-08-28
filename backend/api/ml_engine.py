import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder
import joblib
import os

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'ml_models')
os.makedirs(MODEL_DIR, exist_ok=True)

# ── Keyword-based sentiment lexicon ──────────────────────────────────────────
DISTRESS_KEYWORDS = {
    'high': ['suicidal', 'kill myself', 'end my life', 'hopeless', 'no reason to live',
             'threatened', 'attacked', 'beaten', 'raped', 'terrified', 'dying'],
    'medium': ['scared', 'afraid', 'anxious', 'depressed', 'crying', 'helpless',
               'alone', 'nobody helps', 'no support', 'harassed', 'intimidated'],
    'low': ['worried', 'sad', 'upset', 'confused', 'tired', 'stressed', 'nervous'],
    'positive': ['better', 'improving', 'hopeful', 'supported', 'safe', 'okay', 'fine', 'good'],
}

EMOTION_MAP = {
    'fear': ['scared', 'afraid', 'terrified', 'frightened', 'threatened', 'danger'],
    'sadness': ['sad', 'crying', 'depressed', 'hopeless', 'alone', 'grief', 'loss'],
    'anger': ['angry', 'furious', 'injustice', 'unfair', 'betrayed', 'cheated'],
    'anxiety': ['anxious', 'worried', 'nervous', 'panic', 'stress', 'overwhelmed'],
    'neutral': [],
}

INTERVENTION_MAP = {
    'critical': 'Immediate crisis counselling, emergency medical support, witness protection, and police escort required.',
    'high': 'Priority counselling session within 24 hours, legal aid review, consider relocation support.',
    'medium': 'Schedule counselling within 72 hours, financial assistance review, peer support group.',
    'low': 'Routine follow-up call, provide helpline numbers, monitor weekly.',
}


def analyse_sentiment(text: str) -> float:
    """Returns sentiment score: -1 (very negative) to +1 (very positive)."""
    text_lower = text.lower()
    score = 0.0
    for word in DISTRESS_KEYWORDS['high']:
        if word in text_lower:
            score -= 0.4
    for word in DISTRESS_KEYWORDS['medium']:
        if word in text_lower:
            score -= 0.2
    for word in DISTRESS_KEYWORDS['low']:
        if word in text_lower:
            score -= 0.1
    for word in DISTRESS_KEYWORDS['positive']:
        if word in text_lower:
            score += 0.2
    return max(-1.0, min(1.0, score))


def detect_emotion(text: str) -> str:
    text_lower = text.lower()
    scores = {emotion: sum(1 for kw in keywords if kw in text_lower)
              for emotion, keywords in EMOTION_MAP.items() if keywords}
    if not any(scores.values()):
        return 'neutral'
    return max(scores, key=scores.get)


def compute_distress_score(sentiment: float, voice_stress: float, engagement: float,
                            prev_scores: list) -> dict:
    """
    Combines multiple signals into a 0-100 distress score.
    Higher = more distressed.
    """
    # Invert sentiment: -1 → 100, +1 → 0
    sentiment_component = (1 - sentiment) / 2 * 40  # max 40 pts

    # Voice stress: 0-1 → 0-30 pts
    voice_component = (voice_stress or 0.3) * 30

    # Low engagement = distress signal: 0-1 → 0-20 pts (inverted)
    engagement_component = (1 - (engagement or 0.5)) * 20

    # Trend component: if worsening, add up to 10 pts
    trend_component = 0.0
    if len(prev_scores) >= 2:
        recent_trend = prev_scores[-1] - prev_scores[-2]
        if recent_trend > 5:
            trend_component = min(10, recent_trend)

    score = sentiment_component + voice_component + engagement_component + trend_component
    score = round(min(100, max(0, score)), 2)

    if score >= 75:
        risk = 'critical'
    elif score >= 55:
        risk = 'high'
    elif score >= 35:
        risk = 'medium'
    else:
        risk = 'low'

    # Trend
    trend = 'stable'
    if prev_scores:
        delta = score - prev_scores[-1]
        if delta > 5:
            trend = 'worsening'
        elif delta < -5:
            trend = 'improving'

    explanation = (
        f"Distress score {score}/100 based on: "
        f"sentiment={round(sentiment, 2)} (contributes {round(sentiment_component, 1)} pts), "
        f"voice_stress={round(voice_stress or 0.3, 2)} (contributes {round(voice_component, 1)} pts), "
        f"engagement={round(engagement or 0.5, 2)} (contributes {round(engagement_component, 1)} pts), "
        f"trend_penalty={round(trend_component, 1)} pts. "
        f"Risk level: {risk.upper()}. Trend: {trend}."
    )

    return {
        'score': score,
        'risk_level': risk,
        'trend': trend,
        'explanation': explanation,
        'intervention': INTERVENTION_MAP[risk],
    }


def chatbot_response(message: str, victim_name: str = 'friend', language: str = 'English') -> str:
    msg = message.lower()
    sentiment = analyse_sentiment(msg)
    emotion = detect_emotion(msg)

    if any(w in msg for w in ['suicidal', 'kill myself', 'end my life', 'want to die']):
        return (f"I hear you, {victim_name}. You are not alone. Please call the national crisis helpline "
                f"immediately: 14566 (NHAA) or iCall: 9152987821. A counsellor will help you right now.")

    if any(w in msg for w in ['threatened', 'threat', 'scared', 'danger', 'attack']):
        return (f"Your safety is our priority, {victim_name}. Please contact your assigned officer or "
                f"call 112 immediately. We are escalating your case for witness protection review.")

    if emotion == 'sadness':
        return (f"I understand you're going through a very difficult time, {victim_name}. "
                f"Your feelings are valid. Would you like me to connect you with a counsellor today?")

    if emotion == 'anger':
        return (f"It's completely understandable to feel angry about what happened, {victim_name}. "
                f"The system is here to support you. Would you like an update on your case status?")

    if emotion == 'anxiety':
        return (f"I can sense you're feeling anxious, {victim_name}. Take a deep breath. "
                f"You have support. Can you tell me more about what's worrying you?")

    if sentiment > 0.1:
        return (f"I'm glad to hear you're feeling a bit better, {victim_name}. "
                f"We'll continue to check in with you regularly. Is there anything you need?")

    return (f"Thank you for sharing, {victim_name}. How are you feeling today on a scale of 1-10? "
            f"Your well-being matters to us and we're here to help.")
