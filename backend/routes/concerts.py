from fastapi import APIRouter, HTTPException
from backend.services import spotify_service, concert_service, local_library_service, email_service

router = APIRouter()


@router.post("/check-new")
async def check_new_concerts():
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")

    top_artists = spotify_service.get_top_artists(sp)
    spotify_names = [a["name"] for a in top_artists[:30]]
    spotify_set = {n.lower() for n in spotify_names}
    local_names = [a for a in local_library_service.get_local_artists() if a.lower() not in spotify_set]

    events = await concert_service.get_concerts_all(spotify_names, local_names)
    new_concerts = email_service.find_new_concerts(events)
    email_service.save_known_concerts(events)

    from backend.config import SMTP_PASSWORD
    email_sent = False
    if new_concerts and SMTP_PASSWORD:
        email_sent = email_service.send_concert_alert(new_concerts)

    return {
        "total_concerts": len(events),
        "new_concerts": new_concerts,
        "new_count": len(new_concerts),
        "email_sent": email_sent,
        "email_configured": bool(SMTP_PASSWORD),
    }


@router.get("/")
async def get_concerts():
    sp = spotify_service.get_client()
    if not sp:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")

    top_artists = spotify_service.get_top_artists(sp)
    spotify_names = [a["name"] for a in top_artists[:30]]

    # Local library artists not already covered by Spotify top artists
    spotify_set = {n.lower() for n in spotify_names}
    local_names = [a for a in local_library_service.get_local_artists() if a.lower() not in spotify_set]

    events = await concert_service.get_concerts_all(spotify_names, local_names)

    return {
        "concerts": events,
        "artists_checked": len(spotify_names) + len(local_names),
        "spotify_artists_checked": len(spotify_names),
        "local_artists_checked": len(local_names),
    }
