import spotipy
from spotipy.oauth2 import SpotifyOAuth
from backend.config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI,
    SPOTIFY_SCOPES,
)

CACHE_PATH = ".spotify_cache"


def _get_oauth() -> SpotifyOAuth:
    return SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope=SPOTIFY_SCOPES,
        cache_path=CACHE_PATH,
        show_dialog=False,
    )


def get_auth_url() -> str:
    return _get_oauth().get_authorize_url()


def exchange_code(code: str):
    _get_oauth().get_access_token(code, as_dict=True)


def is_authenticated() -> bool:
    token = _get_oauth().get_cached_token()
    return token is not None


def get_client() -> spotipy.Spotify | None:
    oauth = _get_oauth()
    token = oauth.get_cached_token()
    if not token:
        return None
    if oauth.is_token_expired(token):
        token = oauth.refresh_access_token(token["refresh_token"])
    return spotipy.Spotify(auth=token["access_token"])


def get_recently_played(sp: spotipy.Spotify) -> list:
    results = sp.current_user_recently_played(limit=50)
    seen = set()
    tracks = []
    for item in results["items"]:
        track = item["track"]
        if track["id"] not in seen:
            seen.add(track["id"])
            tracks.append({
                "id": track["id"],
                "name": track["name"],
                "artist": track["artists"][0]["name"],
                "artist_id": track["artists"][0]["id"],
                "uri": track["uri"],
            })
    return tracks


def get_top_tracks(sp: spotipy.Spotify) -> list:
    seen = set()
    tracks = []
    for time_range in ["short_term", "medium_term", "long_term"]:
        results = sp.current_user_top_tracks(limit=50, time_range=time_range)
        for track in results["items"]:
            if track["id"] not in seen:
                seen.add(track["id"])
                tracks.append({
                    "id": track["id"],
                    "name": track["name"],
                    "artist": track["artists"][0]["name"],
                    "artist_id": track["artists"][0]["id"],
                    "uri": track["uri"],
                    "time_range": time_range,
                })
    return tracks


def get_top_artists(sp: spotipy.Spotify) -> list:
    seen = set()
    artists = []
    for time_range in ["long_term", "medium_term", "short_term"]:
        results = sp.current_user_top_artists(limit=50, time_range=time_range)
        for artist in results["items"]:
            if artist["id"] not in seen:
                seen.add(artist["id"])
                artists.append({
                    "id": artist["id"],
                    "name": artist["name"],
                    "genres": artist.get("genres", []),
                    "image": artist["images"][0]["url"] if artist.get("images") else None,
                    "time_range": time_range,
                })
    return artists


def get_saved_albums(sp: spotipy.Spotify) -> list:
    albums = []
    offset = 0
    while True:
        results = sp.current_user_saved_albums(limit=50, offset=offset)
        items = results["items"]
        if not items:
            break
        for item in items:
            album = item["album"]
            added_at = item.get("added_at", "")
            image = album["images"][0]["url"] if album.get("images") else None
            artist_id = album["artists"][0]["id"]
            track_ids = []
            tracks = []
            for t in album["tracks"]["items"]:
                if not t.get("id"):
                    continue
                track_ids.append(t["id"])
                tracks.append({
                    "id": t["id"],
                    "name": t["name"],
                    "artist": t["artists"][0]["name"] if t.get("artists") else album["artists"][0]["name"],
                    "artist_id": artist_id,
                    "uri": t["uri"],
                    "preview_url": t.get("preview_url"),
                    "album": album["name"],
                    "image": image,
                    "added_at": added_at,
                })
            albums.append({
                "id": album["id"],
                "name": album["name"],
                "artist": album["artists"][0]["name"],
                "artist_id": artist_id,
                "image": image,
                "added_at": added_at,
                "track_ids": track_ids,
                "tracks": tracks,
            })
        offset += 50
        if len(items) < 50:
            break
    return albums


def get_recommendations(
    known_track_ids: set,
    saved_albums: list,
    limit: int = 30,
) -> list:
    import random
    from datetime import datetime, timedelta, timezone

    cutoff = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%S")

    forgotten: list = []  # albums saved > 1 year ago, no recently-played tracks
    newer: list = []
    seen: set = set()

    for album in saved_albums:
        added_at = album.get("added_at", "")
        is_old = bool(added_at) and added_at < cutoff
        for track in album.get("tracks", []):
            tid = track.get("id")
            if tid and tid not in known_track_ids and tid not in seen:
                seen.add(tid)
                tagged = {**track, "forgotten": is_old}
                if is_old:
                    forgotten.append(tagged)
                else:
                    newer.append(tagged)

    random.shuffle(forgotten)
    random.shuffle(newer)

    # Bias 70% toward forgotten gems, 30% toward newer additions
    n_old = min(int(limit * 0.7), len(forgotten))
    n_new = min(limit - n_old, len(newer))
    # Backfill whichever bucket ran short
    remaining = limit - n_old - n_new
    if remaining > 0:
        n_old = min(n_old + remaining, len(forgotten))
        remaining = limit - n_old - n_new
        n_new = min(n_new + remaining, len(newer))

    result = forgotten[:n_old] + newer[:n_new]
    random.shuffle(result)
    return result


def search_artist_tracks(sp: spotipy.Spotify, artist_name: str, limit: int = 2) -> list:
    try:
        results = sp.search(q=f'artist:"{artist_name}"', type="track", limit=limit)
        tracks = []
        for item in results["tracks"]["items"]:
            image = item["album"]["images"][0]["url"] if item["album"].get("images") else None
            tracks.append({
                "id": item["id"],
                "name": item["name"],
                "artist": item["artists"][0]["name"],
                "artist_id": item["artists"][0]["id"],
                "uri": item["uri"],
                "preview_url": item.get("preview_url"),
                "album": item["album"]["name"],
                "image": image,
                "source": "local_library",
            })
        return tracks
    except Exception:
        return []



def create_playlist(sp: spotipy.Spotify, name: str, description: str = "") -> dict:
    payload = {"name": name, "public": False, "collaborative": False, "description": description}
    result = sp._post("me/playlists", payload=payload)
    return {"id": result["id"], "url": result["external_urls"]["spotify"]}


def add_tracks_to_playlist(sp: spotipy.Spotify, playlist_id: str, track_uris: list):
    for i in range(0, len(track_uris), 100):
        sp.playlist_add_items(playlist_id, track_uris[i:i + 100])
