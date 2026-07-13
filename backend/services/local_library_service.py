import os
import random

LOCAL_MUSIC_PATH = "/mnt/plex-music"

_SKIP_ARTISTS = {"Unknown artist", "Various Artists", "Various Classical Artists", "Recorded by RecForge"}


def get_local_artists() -> list[str]:
    artists: set[str] = set()

    # CD Rips and Google Music — each subfolder is an artist name
    for folder in ("CD Rips", "Google Music"):
        path = os.path.join(LOCAL_MUSIC_PATH, folder)
        if os.path.isdir(path):
            for name in os.listdir(path):
                if os.path.isdir(os.path.join(path, name)):
                    artists.add(name.strip())

    # Bandcamp Downloads — flat files/folders named "Artist - Album [- Track].ext"
    bc_path = os.path.join(LOCAL_MUSIC_PATH, "Bandcamp Downloads")
    if os.path.isdir(bc_path):
        for name in os.listdir(bc_path):
            if " - " in name:
                artist = name.split(" - ")[0].strip()
                if artist:
                    artists.add(artist)

    artists -= _SKIP_ARTISTS
    return sorted(artists, key=str.casefold)


def sample_artists(n: int = 20) -> list[str]:
    artists = get_local_artists()
    return random.sample(artists, min(n, len(artists)))


def get_library_stats() -> dict:
    if not os.path.isdir(LOCAL_MUSIC_PATH):
        return {"mounted": False, "total_artists": 0}

    artists = get_local_artists()
    return {
        "mounted": True,
        "total_artists": len(artists),
    }
