from fastapi import APIRouter
from backend.services import hemlok_service

router = APIRouter()


@router.get("/")
def get_hemlok():
    return hemlok_service.get_hemlok_recordings()
