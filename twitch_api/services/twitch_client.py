import requests
from .twitch_auth import TwitchTokenManager

HELIX_USERS_URL= "https://api.twitch.tv/helix/users"

token_manager = TwitchTokenManager()

class TwitchAPIError(Exception):
    """Communication error or invalid answer when consulting Twitch."""

def request_twitch_users(username: str, *, force_refresh: bool = False):
    token = token_manager.get_token(force_refresh=force_refresh)
    response = requests.get(
        HELIX_USERS_URL,
        params={"login": username},
        headers={
            "Client-Id": token_manager.client_id,
            "Authorization": f"Bearer {token}",
        },
        timeout=10
    )
    return response

def get_twitch_streamer_info(username: str):
    response = request_twitch_users(username)
    if response.status_code == 401:
        response = request_twitch_users(username, force_refresh=True)

    response.raise_for_status()
    return response.json()

def search_streamer_in_twitch(username: str):
    clean_name = username.strip().lower()
    if not clean_name:
        return None

    try:
        data = get_twitch_streamer_info(clean_name)
    except requests.RequestException as err:
        raise TwitchAPIError(f"Twitch API Error: {err}") from err

    users = data.get("data", [])
    if not users:
        return None
    return users[0]