from django.db import models

# Create your models here.
class TwitchUser(models.Model):
    name = models.CharField(max_length=100)
    followed_streamers = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "twitch_users"
        ordering = ["id"]

class StreamerPreference(models.Model):
    class PreferenceChoice(models.TextChoices):
        LIKE = "like", "like"
        DISLIKE = "dislike", "dislike"

    user = models.ForeignKey(
        TwitchUser,
        on_delete=models.CASCADE,
        related_name="preferences",
        db_column="user_id",
    )
    streamer_name = models.CharField(max_length=100)
    preference = models.CharField(
        max_length=7,
        choices=PreferenceChoice.choices,
    )

    class Meta:
        db_table = "streamer_preferences"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "streamer_name"],
                name="unique_user_streamer",
            )
        ]

class UserPlaylist(models.Model):
    user = models.ForeignKey(
        TwitchUser,
        on_delete=models.CASCADE,
        related_name="playlists",
        db_column="user_id"
    )
    playlist_name = models.CharField(max_length=100)
    streamers = models.CharField(max_length=255)

    class Meta:
        db_table = "user_playlists"
