import os

HEMLOK_PATH = "/mnt/plex-music/Hemlok"
_AUDIO_EXTS = {".mp3", ".flac", ".wav", ".aiff", ".m4a", ".ogg", ".opus"}
_SKIP_DIRS = {"Lyrics", "__MACOSX"}


def get_hemlok_recordings() -> dict:
    if not os.path.isdir(HEMLOK_PATH):
        return {"available": False, "sections": []}

    sections = []
    loose = []

    for entry in sorted(os.listdir(HEMLOK_PATH)):
        full = os.path.join(HEMLOK_PATH, entry)
        ext = os.path.splitext(entry)[1].lower()

        if os.path.isdir(full) and entry not in _SKIP_DIRS:
            tracks = sorted(
                os.path.splitext(f)[0]
                for f in os.listdir(full)
                if os.path.splitext(f)[1].lower() in _AUDIO_EXTS
            )
            if tracks:
                sections.append({"name": entry, "tracks": tracks})
        elif ext in _AUDIO_EXTS:
            loose.append(os.path.splitext(entry)[0])

    if loose:
        sections.insert(0, {"name": "Recordings", "tracks": sorted(loose)})

    return {"available": True, "sections": sections}
