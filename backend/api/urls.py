from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

router = DefaultRouter()
router.register('victims', views.VictimViewSet)
router.register('interactions', views.InteractionViewSet)
router.register('distress-scores', views.DistressScoreViewSet)
router.register('alerts', views.AlertViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('chat/', views.chat_endpoint, name='chat'),
    path('dashboard/', views.dashboard_stats, name='dashboard'),
    path('victims/<int:pk>/trend/', views.victim_trend, name='victim_trend'),
    path('alerts/<int:pk>/resolve/', views.resolve_alert, name='resolve_alert'),
    path('health/', views.health_check, name='health'),
]
