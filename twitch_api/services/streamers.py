from .twitch_client import search_streamer_in_twitch

def parse_streamer_candidates(raw_streamers: str):
    return [
        name.strip().lower()
        for name in raw_streamers.split(",")
        if name.strip()
    ]

def check_and_validate_playlist_streamers(streamer_candidates: list[str]):
    valid_streamers: list[str] = []
    display_names: list[str] = []
    seen: set[str] = set()

    for name in streamer_candidates:
        streamer = search_streamer_in_twitch(name)
        if streamer:
            valid_streamer = streamer["login"].lower()
            if valid_streamer not in seen:
                seen.add(valid_streamer)
                valid_streamers.append(valid_streamer)
                display_names.append(streamer["display_name"])

    return valid_streamers, display_names
