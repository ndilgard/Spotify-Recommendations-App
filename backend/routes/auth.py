import os
from fastapi import APIRouter
from fastapi.responses import RedirectResponse
from backend.services import spotify_service

router = APIRouter()


@router.get("/login")
def login():
    return RedirectResponse(spotify_service.get_auth_url())


@router.get("/callback")
def callback(code: str = None, error: str = None):
    if error or not code:
        return RedirectResponse("/?auth=error")
    spotify_service.exchange_code(code)
    return RedirectResponse("/?auth=success")


@router.get("/status")
def status():
    return {"authenticated": spotify_service.is_authenticated()}


@router.get("/logout")
def logout():
    if os.path.exists(".spotify_cache"):
        os.remove(".spotify_cache")
    return {"status": "logged out"}
