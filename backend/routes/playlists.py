from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.services import spotify_service

router = APIRouter()


class PlaylistRequest(BaseModel):
    name: str
    track_uris: list[str]
    description: str = ""


@router.get("/")
def list_playlists():
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    results = sp.current_user_playlists(limit=20)
    playlists = []
    for item in (results.get("items") or []):
        if not item:
            continue
        image = item["images"][0]["url"] if item.get("images") else None
        playlists.append({
            "id": item["id"],
            "name": item["name"],
            "track_count": item["tracks"]["total"],
            "url": item["external_urls"]["spotify"],
            "image": image,
        })
    return {"playlists": playlists}


@router.post("/create")
def create_playlist(req: PlaylistRequest):
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    playlist = spotify_service.create_playlist(sp, req.name, req.description)
    spotify_service.add_tracks_to_playlist(sp, playlist["id"], req.track_uris)
    return {"url": playlist["url"], "id": playlist["id"]}
