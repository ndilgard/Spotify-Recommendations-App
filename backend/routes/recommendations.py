from fastapi import APIRouter, HTTPException
from backend.services import spotify_service, recommendation_service

router = APIRouter()


@router.get("/")
def get_recommendations():
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    return recommendation_service.build_recommendations(sp)
