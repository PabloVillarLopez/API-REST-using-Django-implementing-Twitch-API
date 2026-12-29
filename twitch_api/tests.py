from django.test import TestCase

from django.db import IntegrityError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch

from .models import StreamerPreference, TwitchUser, UserPlaylist
from .services.streamers import check_and_validate_playlist_streamers, parse_streamer_candidates
from .services.twitch_client import TwitchAPIError

# Create your tests here.
VALID_PREFERENCE = "like"
UPDATED_PREFERENCE = "dislike"

class StreamerServiceTests(TestCase):
    def test_parse_streamer_candidates_normalizes_and_drops_empty(self):
        result = parse_streamer_candidates(" Ibai, , AURONPLAY,  ibai, ")
        self.assertEqual(result, ["ibai", "auronplay", "ibai"])

    def test_parse_streamer_candidates_empty_or_commas(self):
        self.assertEqual(parse_streamer_candidates(" ,  , "), [])

    @patch("twitch_api.services.streamers.search_streamer_in_twitch")
    def test_validate_playlist_streamers_deduplicates_and_skips_missing(self, mock_search):
        mock_search.side_effect = [
            {"login": "Ibai", "display_name": "ibai"},
            None,
            {"login": "ibai", "display_name": "ibai"},
            {"login": "AuronPlay", "display_name": "auronplay"},
        ]

        logins, displays = check_and_validate_playlist_streamers(["ibai", "ghost", "IBAI", "auronplay"])

        self.assertEqual(logins, ["ibai", "auronplay"])
        self.assertEqual(displays, ["ibai", "auronplay"])

    @patch("twitch_api.services.streamers.search_streamer_in_twitch", side_effect=TwitchAPIError("boom"))
    def test_validate_playlist_streamers_propagates_twitch_api_error(self, _mock_search):
        with self.assertRaises(TwitchAPIError):
            check_and_validate_playlist_streamers(["ibai"])

class TwitchUserViewSetTests(APITestCase):
    def test_crud_flow(self):
        list_url = reverse("user-list")

        create_res = self.client.post(list_url, {"username": "demo_user"}, format="json")
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        user_id = create_res.data["id"]

        get_res = self.client.get(reverse("user-detail", args=[user_id]))
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data["username"], "demo_user")

        patch_res = self.client.patch(
            reverse("user-detail", args=[user_id]),
            {"username": "demo_updated"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["username"], "demo_updated")

        delete_res = self.client.delete(reverse("user-detail", args=[user_id]))
        self.assertEqual(delete_res.status_code, status.HTTP_204_NO_CONTENT)

class StreamerPreferenceViewSetTests(APITestCase):
    def setUp(self):
        self.user = TwitchUser.objects.create(username="pablo")
        self.other_user = TwitchUser.objects.create(username="alice")
        self.url = reverse("streamer-preferences-list")

    @patch("twitch_api.views.search_streamer_in_twitch")
    def test_create_and_upsert_preference(self, mock_search):
        mock_search.return_value = {"login": "Ibai", "display_name": "ibai"}

        first = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "streamer_name": "ibai",
                "preference": VALID_PREFERENCE,
            },
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(first.data["streamer"], "ibai")
        self.assertEqual(StreamerPreference.objects.count(), 1)

        second = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "streamer_name": "IBAI",
                "preference": UPDATED_PREFERENCE,
            },
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(StreamerPreference.objects.count(), 1)
        pref = StreamerPreference.objects.get(user=self.user, streamer_name="ibai")
        self.assertEqual(pref.preference, UPDATED_PREFERENCE)

    @patch("twitch_api.views.search_streamer_in_twitch", return_value=None)
    def test_streamer_not_found_returns_404(self, _mock_search):
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "streamer_name": "doesnotexist_xyz",
                "preference": VALID_PREFERENCE,
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(StreamerPreference.objects.count(), 0)

    @patch("twitch_api.views.search_streamer_in_twitch", side_effect=TwitchAPIError("down"),)
    def test_twitch_unavailable_returns_502(self, _mock_search):
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "streamer_name": "ibai",
                "preference": VALID_PREFERENCE,
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(result.data, {"detail": "Twitch API unavailable."})

    @patch("twitch_api.views.search_streamer_in_twitch")
    @patch("twitch_api.views.StreamerPreference.objects.update_or_create")
    def test_integrity_error_returns_409(self, mock_upsert, mock_search):
        mock_search.return_value = {"login": "ibai", "display_name": "ibai"}
        mock_upsert.side_effect = IntegrityError("conflict")

        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "streamer_name": "ibai",
                "preference": VALID_PREFERENCE,
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_409_CONFLICT)

    def test_filter_by_user_id(self):
        StreamerPreference.objects.create(
            user=self.user, streamer_name="ibai", preference=VALID_PREFERENCE
        )

        StreamerPreference.objects.create(
            user=self.other_user, streamer_name="auronplay", preference=VALID_PREFERENCE
        )

        result = self.client.get(self.url, {"user_id": self.user.id})
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data[0]["user"], self.user.id)

class UserPlaylistViewSetTests(APITestCase):
    def setUp(self):
        self.user = TwitchUser.objects.create(username="pablo")
        self.other_user = TwitchUser.objects.create(username="alice")
        self.url = reverse("user-playlist-list")

    def test_empty_streamers_returns_400(self):
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "playlist_name": "Empty",
                "streamers": " ,   ",
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(result.data, {"detail": "Streamers list cannot be empty."})

    @patch("twitch_api.services.streamers.search_streamer_in_twitch")
    def test_create_playlist_deduplicates_and_filters_missing(self, mock_search):
        mock_search.side_effect = [
            {"login": "Ibai", "display_name": "ibai"},
            {"login": "Ibai", "display_name": "ibai"},
            None,
        ]
        
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "playlist_name": "Main",
                "streamers": " ibai, IBAI, ghost ",
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_201_CREATED)
        self.assertEqual(result.data["streamers"], "ibai")
        self.assertEqual(result.data["streamers_display"], ["ibai"])

    @patch("twitch_api.services.streamers.search_streamer_in_twitch", return_value=None)
    def test_all_streamers_missing_returns_404(self, _mock_search):
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "playlist_name": "Ghost",
                "streamers": "ghost1,ghost2",
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(UserPlaylist.objects.count(), 0)

    @patch("twitch_api.services.streamers.search_streamer_in_twitch", side_effect=TwitchAPIError("down"))
    def test_playlist_twitch_unavailable_returns_502(self, _mock_search):
        result = self.client.post(
            self.url,
            {
                "user": self.user.id,
                "playlist_name": "Down",
                "streamers": "ibai",
            },
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(result.data, {"detail": "Twitch API unavailable."})

    def test_filter_by_user_id(self):
        UserPlaylist.objects.create(
            user=self.user, playlist_name="Mine", streamers="ibai"
        )

        UserPlaylist.objects.create(
            user=self.other_user, playlist_name="Theirs", streamers="auronplay"
        )

        result = self.client.get(self.url, {"user_id": self.user.id})
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data[0]["playlist_name"], "Mine")

class TwitchStreamerSearchViewTests(APITestCase):
    def test_missing_username_returns_400(self):
        result = self.client.get(reverse("twitch-search"))
        self.assertEqual(result.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("twitch_api.views.search_streamer_in_twitch")
    def test_search_by_query_and_path(self, mock_search):
        payload = {"login": "ibai", "display_name": "ibai"}
        mock_search.return_value = payload

        query_result = self.client.get(reverse("twitch-search"), {"username": "ibai"})
        path_result = self.client.get(reverse("twitch-streamer-detail", args=["ibai"]))

        self.assertEqual(query_result.status_code, status.HTTP_200_OK)
        self.assertEqual(query_result.data, payload)
        self.assertEqual(path_result.status_code, status.HTTP_200_OK)
        self.assertEqual(path_result.data, payload)

    @patch("twitch_api.views.search_streamer_in_twitch", return_value=None)
    def test_search_not_found_by_path_returns_404(self, _mock_search):
        result = self.client.get(reverse("twitch-streamer-detail", args=["ghost"]))
        self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)

    @patch("twitch_api.views.search_streamer_in_twitch", return_value=None)
    def test_search_not_found_by_query_returns_404(self, _mock_search):
        result = self.client.get(reverse("twitch-search"), {"username": "ghost"})
        self.assertEqual(result.status_code, status.HTTP_404_NOT_FOUND)

    @patch("twitch_api.views.search_streamer_in_twitch", side_effect=TwitchAPIError("down"))
    def test_search_twitch_unavailable_returns_502(self, _mock_search):
        result = self.client.get(reverse("twitch-search"), {"username": "ibai"})
        self.assertEqual(result.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(result.data, {"detail": "Twitch API unavailable."})