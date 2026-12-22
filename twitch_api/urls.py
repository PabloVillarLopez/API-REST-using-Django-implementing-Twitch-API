from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import TwitchUserViewSet, TwitchStreamerSearchView, StreamerPreferenceViewSet, UserPlaylistViewSet

router = DefaultRouter()
router.register(r'users', TwitchUserViewSet, basename='user')
router.register(r'preferences', StreamerPreferenceViewSet, basename='streamer-preferences')
router.register(r'playlists', UserPlaylistViewSet, basename='user-playlist')

urlpatterns = [
    path("", include(router.urls)),
    path("twitch/search/", TwitchStreamerSearchView.as_view(), name="twitch-search"),
    path("twitch/streamers/<str:username>/", TwitchStreamerSearchView.as_view(), name="twitch-streamer-detail")
]