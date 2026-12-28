from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import IntegrityError

from .services.twitch_client import TwitchAPIError, search_streamer_in_twitch
from .models import TwitchUser, StreamerPreference, UserPlaylist
from .serializers import TwitchUserSerializer, StreamerPreferenceSerializer, UserPlaylistSerializer

# Create your views here.
class TwitchUserViewSet(viewsets.ModelViewSet):
    queryset = TwitchUser.objects.all()
    serializer_class = TwitchUserSerializer

class StreamerPreferenceViewSet(viewsets.ModelViewSet):
    queryset = StreamerPreference.objects.select_related("user").all()
    serializer_class = StreamerPreferenceSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        user_id = self.request.query_params.get("user_id")
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        streamer_name = serializer.validated_data["streamer_name"]
        preference = serializer.validated_data["preference"]

        try:
            streamer = search_streamer_in_twitch(streamer_name)
        except TwitchAPIError:
            return Response(
                {"detail": "Twitch API unavailable."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if not streamer:
            return Response(
                {"detail": "Streamer not found on Twitch."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            obj, created = StreamerPreference.objects.update_or_create(
                user=user,
                streamer_name=streamer["login"].lower(),
                defaults={"preference": preference},
            )
        except IntegrityError:
            return Response(
                {"detail": "Database conflict while saving preference."},
                status=status.HTTP_409_CONFLICT,
            )

        response = self.get_serializer(obj).data
        response["message"] = "Preference saved successfully"
        response["streamer"] = streamer["display_name"]
        statusCode = status.HTTP_201_CREATED if created else status.HTTP_200_OK

        return Response(response, statusCode)

class UserPlaylistViewSet(viewsets.ModelViewSet):
    queryset = UserPlaylist.objects.select_related("user").all()
    serializer_class = UserPlaylistSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        user_id = self.request.query_params.get("user_id")
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset

class TwitchStreamerSearchView(APIView):
    def get(self, request, username: str | None = None):
        raw_username = username if username is not None else request.query_params.get("username", "")
        clean_username = raw_username.strip()
        if not clean_username:
            return Response({"detail": "Username is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            streamer = search_streamer_in_twitch(clean_username)
        except TwitchAPIError as err:
            return Response(
                {"detail": f"Twitch API error: {err}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if not streamer:
            return Response(
                {"detail": "Streamer not found on Twitch."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(streamer, status=status.HTTP_200_OK)
        