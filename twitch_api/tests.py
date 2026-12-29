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
    def test_validate_playlist_streamers_propagates_twitch_api_error(self, mock_search):
        with self.assertRaises(TwitchAPIError):
            check_and_validate_playlist_streamers(["ibai"])