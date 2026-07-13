import asyncio
import time
import httpx
from backend.config import (
    TICKETMASTER_API_KEY,
    BANDSINTOWN_APP_ID,
    CONCERT_CITY,
    CONCERT_STATE,
    CONCERT_RADIUS_MILES,
)

TICKETMASTER_URL = "https://app.ticketmaster.com/discovery/v2/events.json"
BANDSINTOWN_URL  = "https://rest.bandsintown.com/artists/{}/events"

_NEARBY_STATES = {"MA", "CT", "RI", "NH", "VT", "ME", "NY"}

_CACHE_TTL = 3600  # 1 hour
_cache: dict[str, tuple[float, list]] = {}


def _cache_get(key: str) -> list | None:
    entry = _cache.get(key)
    if entry and time.time() - entry[0] < _CACHE_TTL:
        return entry[1]
    return None


def _cache_set(key: str, value: list) -> None:
    _cache[key] = (time.time(), value)


async def _ticketmaster_events(client: httpx.AsyncClient, artist_name: str) -> list:
    cached = _cache_get(f"tm:{artist_name}")
    if cached is not None:
        return cached
    params = {
        "apikey": TICKETMASTER_API_KEY,
        "keyword": artist_name,
        "city": CONCERT_CITY,
        "stateCode": CONCERT_STATE,
        "countryCode": "US",
        "radius": CONCERT_RADIUS_MILES,
        "unit": "miles",
        "classificationName": "music",
        "size": 10,
        "sort": "date,asc",
    }
    try:
        resp = await client.get(TICKETMASTER_URL, params=params)
        data = resp.json()
        events = data.get("_embedded", {}).get("events", [])
        results = []
        for e in events:
            venue = e.get("_embedded", {}).get("venues", [{}])[0]
            start = e.get("dates", {}).get("start", {})
            results.append({
                "artist": artist_name,
                "event_name": e.get("name"),
                "date": start.get("localDate", "TBD"),
                "time": start.get("localTime", ""),
                "venue": venue.get("name"),
                "city": venue.get("city", {}).get("name"),
                "state": venue.get("state", {}).get("stateCode"),
                "url": e.get("url"),
                "source": "Ticketmaster",
            })
        _cache_set(f"tm:{artist_name}", results)
        return results
    except Exception:
        return []


async def _bandsintown_events(client: httpx.AsyncClient, artist_name: str) -> list:
    cached = _cache_get(f"bit:{artist_name}")
    if cached is not None:
        return cached
    url = BANDSINTOWN_URL.format(artist_name.replace("/", "%2F"))
    params = {"app_id": BANDSINTOWN_APP_ID, "date": "upcoming"}
    try:
        resp = await client.get(url, params=params)
        events = resp.json()
        if not isinstance(events, list):
            _cache_set(f"bit:{artist_name}", [])
            return []
        results = []
        for e in events:
            venue = e.get("venue", {})
            if venue.get("country") not in ("United States", "US"):
                continue
            if venue.get("region") not in _NEARBY_STATES:
                continue
            dt = e.get("datetime", "")
            results.append({
                "artist": artist_name,
                "event_name": e.get("title") or f"{artist_name} at {venue.get('name')}",
                "date": dt[:10] if dt else "TBD",
                "time": dt[11:16] if len(dt) > 10 else "",
                "venue": venue.get("name"),
                "city": venue.get("city"),
                "state": venue.get("region"),
                "url": e.get("url"),
                "source": "Bandsintown",
            })
        _cache_set(f"bit:{artist_name}", results)
        return results
    except Exception:
        return []


async def get_concerts_all(spotify_artists: list[str], local_artists: list[str]) -> list:
    sem = asyncio.Semaphore(15)
    all_events: list = []
    seen: set = set()

    async def fetch_spotify(client: httpx.AsyncClient, name: str) -> list:
        async with sem:
            tm = await _ticketmaster_events(client, name)
        async with sem:
            bit = await _bandsintown_events(client, name)
        for e in tm + bit:
            e["artist_source"] = "spotify"
        return tm + bit

    async def fetch_local(client: httpx.AsyncClient, name: str) -> list:
        async with sem:
            bit = await _bandsintown_events(client, name)
        for e in bit:
            e["artist_source"] = "local_library"
        return bit

    async with httpx.AsyncClient(timeout=10) as client:
        tasks = (
            [fetch_spotify(client, a) for a in spotify_artists] +
            [fetch_local(client, a) for a in local_artists]
        )
        results = await asyncio.gather(*tasks, return_exceptions=True)

    for batch in results:
        if isinstance(batch, Exception):
            continue
        for event in batch:
            key = f"{event['artist']}|{event['date']}|{event['venue']}"
            if key not in seen:
                seen.add(key)
                all_events.append(event)

    all_events.sort(key=lambda e: e["date"] if e["date"] != "TBD" else "9999")
    return all_events
