from rest_framework import serializers
from .models import TwitchUser, StreamerPreference, UserPlaylist

class TwitchUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = TwitchUser
        fields = ["id", "name", "followed_streamers"]
        read_only_fields = ["id"]

class StreamerPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = StreamerPreference
        fields = ["id", "user", "streamer_name", "preference"]
        read_only_fields = ["id"]

class UserPlaylistSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPlaylist
        fields = ["id", "user", "playlist_name", "streamers"]
        read_only_fields = ["id"]