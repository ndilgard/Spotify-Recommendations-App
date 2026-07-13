from fastapi import APIRouter, HTTPException
from backend.services import spotify_service

router = APIRouter()


@router.get("/")
def get_stats():
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated")

    artists_by_range: dict = {}
    tracks_by_range: dict = {}

    for tr in ["short_term", "medium_term", "long_term"]:
        r = sp.current_user_top_artists(limit=50, time_range=tr)
        artists_by_range[tr] = [
            {
                "id": a["id"],
                "name": a["name"],
                "genres": a.get("genres", []),
                "image": a["images"][0]["url"] if a.get("images") else None,
            }
            for a in r["items"]
        ]
        r = sp.current_user_top_tracks(limit=50, time_range=tr)
        tracks_by_range[tr] = [
            {
                "id": t["id"],
                "name": t["name"],
                "artist": t["artists"][0]["name"],
                "uri": t["uri"],
                "image": t["album"]["images"][0]["url"] if t["album"].get("images") else None,
            }
            for t in r["items"]
        ]

    return {"artists_by_range": artists_by_range, "tracks_by_range": tracks_by_range}
