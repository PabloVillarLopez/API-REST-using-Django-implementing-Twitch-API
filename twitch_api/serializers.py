from rest_framework import serializers
from .models import TwitchUser, StreamerPreference, UserPlaylist

class TwitchUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = TwitchUser
        fields = ["id", "name", "followed_streamers"]
        read_only_fields = ["id"]

    def validate_name(self, value: str):
        clean_name = value.strip().lower()
        if not clean_name:
            raise serializers.ValidationError("The username can not be empty.")
        return clean_name

class StreamerPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = StreamerPreference
        fields = ["id", "user", "streamer_name", "preference"]
        read_only_fields = ["id"]
        validators = []

    def validate_streamer_name(self, value: str):
        clean_streamer_name = value.strip().lower()
        if not clean_streamer_name:
            raise serializers.ValidationError("The streamer name can not be empty.")
        return clean_streamer_name


class UserPlaylistSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPlaylist
        fields = ["id", "user", "playlist_name", "streamers"]
        read_only_fields = ["id"]

    def validate_playlist_name(self, value: str):
        clean_playlist_name = value.strip()
        if not clean_playlist_name:
            raise serializers.ValidationError("The playlist name can not be empty.")
        return clean_playlist_name