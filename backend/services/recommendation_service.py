import random
import spotipy
from concurrent.futures import ThreadPoolExecutor
from backend.services import spotify_service, local_library_service

# Each entry: display_name -> {"detect": [...keywords], "seeds": [...artist names]}
# detect keywords are checked against the user's top-artist genre strings.
# If none match, that category is "unexplored" and we search for its seed artists.
_DISCOVERY_CATALOG = {
    "Hip-Hop": {
        "detect": ["hip hop", "rap", "trap", "drill", "grime", "boom bap"],
        "seeds":  ["Kendrick Lamar", "J. Cole", "Tyler, the Creator", "Frank Ocean", "Kanye West"],
    },
    "Classical": {
        "detect": ["classical", "orchestra", "symphony", "chamber", "baroque"],
        "seeds":  ["Ludwig van Beethoven", "Wolfgang Amadeus Mozart", "Frédéric Chopin", "Claude Debussy"],
    },
    "R&B / Soul": {
        "detect": ["r&b", "soul", "neo soul", "motown"],
        "seeds":  ["D'Angelo", "Erykah Badu", "Anderson .Paak", "SZA", "H.E.R."],
    },
    "Latin": {
        "detect": ["latin", "salsa", "cumbia", "reggaeton", "bossa nova", "samba"],
        "seeds":  ["Bad Bunny", "Rosalía", "Natalia Lafourcade", "J Balvin", "Caetano Veloso"],
    },
    "Country": {
        "detect": ["country", "outlaw country"],
        "seeds":  ["Johnny Cash", "Kacey Musgraves", "Chris Stapleton", "Sturgill Simpson"],
    },
    "Reggae": {
        "detect": ["reggae", "dub", "dancehall", "roots reggae"],
        "seeds":  ["Toots and the Maytals", "Damian Marley", "Steel Pulse", "Culture"],
    },
    "K-Pop": {
        "detect": ["k-pop", "k-indie", "korean pop"],
        "seeds":  ["BTS", "BLACKPINK", "NewJeans", "aespa", "IU"],
    },
    "Afrobeats": {
        "detect": ["afrobeat", "afropop", "afrobashment", "afrofuturism"],
        "seeds":  ["Burna Boy", "Wizkid", "Fela Kuti", "Davido", "Angelique Kidjo"],
    },
    "Gospel": {
        "detect": ["gospel", "christian", "ccm", "worship"],
        "seeds":  ["Mahalia Jackson", "Kirk Franklin", "Aretha Franklin", "Mavis Staples"],
    },
    "Opera": {
        "detect": ["opera", "operatic", "aria"],
        "seeds":  ["Luciano Pavarotti", "Maria Callas", "Andrea Bocelli", "Renée Fleming"],
    },
    "Flamenco": {
        "detect": ["flamenco", "nuevo flamenco"],
        "seeds":  ["Paco de Lucía", "Camarón de la Isla", "Diego el Cigala"],
    },
    "Bluegrass": {
        "detect": ["bluegrass", "old-time", "newgrass"],
        "seeds":  ["Bill Monroe", "Alison Krauss", "Nickel Creek", "The Infamous Stringdusters"],
    },
}


def build_recommendations(sp) -> dict:
    recently_played = spotify_service.get_recently_played(sp)
    top_tracks = spotify_service.get_top_tracks(sp)
    top_artists = spotify_service.get_top_artists(sp)
    saved_albums = spotify_service.get_saved_albums(sp)

    known_ids = set()
    for t in recently_played:
        known_ids.add(t["id"])
    for t in top_tracks:
        known_ids.add(t["id"])

    fresh = spotify_service.get_recommendations(
        known_track_ids=known_ids,
        saved_albums=saved_albums,
        limit=40,
    )

    local_tracks = _get_local_library_tracks(sp, known_ids)
    lib_stats = local_library_service.get_library_stats()

    # Build artist→genres map from top artists (already fetched, no extra calls).
    # /v1/artists batch endpoint is restricted in dev mode, so we only use what we have.
    artist_genres: dict = {a["id"]: a.get("genres", []) for a in top_artists}

    # Attach genres to all tracks (local/discovery artists not in top-artists get [])
    for track in fresh:
        track["genres"] = artist_genres.get(track.get("artist_id"), [])
    for track in local_tracks:
        track["genres"] = artist_genres.get(track.get("artist_id"), [])

    # Discovery tracks — genres outside the user's usual listening
    discovery_tracks = _get_discovery_tracks(sp, top_artists, known_ids)
    for track in discovery_tracks:
        track["genres"] = artist_genres.get(track.get("artist_id"), [])

    return {
        "recommendations": fresh,
        "local_library_recommendations": local_tracks,
        "discovery_recommendations": discovery_tracks,
        "top_artists": top_artists[:20],
        "recently_played": recently_played[:20],
        "saved_album_count": len(saved_albums),
        "local_library_stats": lib_stats,
    }


def _get_discovery_tracks(sp: spotipy.Spotify, top_artists: list, known_ids: set) -> list:
    # Flatten all genres the user already listens to on Spotify
    user_genres: set[str] = set()
    for artist in top_artists:
        for g in artist.get("genres", []):
            user_genres.add(g.lower())

    # Find categories whose detection keywords don't appear in the user's genre set
    unexplored = [
        (label, info)
        for label, info in _DISCOVERY_CATALOG.items()
        if not any(any(kw in g for kw in info["detect"]) for g in user_genres)
    ]

    if not unexplored:
        return []

    random.shuffle(unexplored)
    selected = unexplored[:3]

    results = []
    seen: set[str] = set()

    for label, info in selected:
        # Sample 2 seed artists per genre, fetch their top tracks
        seeds = random.sample(info["seeds"], min(2, len(info["seeds"])))
        category_tracks = []
        for artist_name in seeds:
            try:
                resp = sp.search(q=f'artist:"{artist_name}"', type="track", limit=10)
                category_tracks.extend(resp["tracks"]["items"])
            except Exception:
                pass

        # Sort by popularity and take the best unique tracks
        category_tracks.sort(key=lambda t: t.get("popularity", 0), reverse=True)
        count = 0
        for item in category_tracks:
            tid = item.get("id")
            if not tid or tid in known_ids or tid in seen:
                continue
            seen.add(tid)
            image = item["album"]["images"][0]["url"] if item["album"].get("images") else None
            results.append({
                "id": tid,
                "name": item["name"],
                "artist": item["artists"][0]["name"],
                "artist_id": item["artists"][0]["id"],
                "uri": item["uri"],
                "preview_url": item.get("preview_url"),
                "album": item["album"]["name"],
                "image": image,
                "source": "discovery",
                "genre_label": label,
            })
            count += 1
            if count >= 4:
                break

    return results


def _get_local_library_tracks(sp: spotipy.Spotify, known_ids: set) -> list:
    sampled = local_library_service.sample_artists(20)
    if not sampled:
        return []

    token = sp._auth

    def fetch(artist_name: str) -> list:
        client = spotipy.Spotify(auth=token)
        return spotify_service.search_artist_tracks(client, artist_name, limit=2)

    results = []
    seen: set[str] = set()

    with ThreadPoolExecutor(max_workers=5) as executor:
        for tracks in executor.map(fetch, sampled):
            for track in tracks:
                tid = track.get("id")
                if tid and tid not in known_ids and tid not in seen:
                    seen.add(tid)
                    results.append(track)

    return results
