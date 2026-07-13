from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from backend.config import APP_SECRET_KEY
from backend.routes import auth, recommendations, playlists, concerts, stats, hemlok

app = FastAPI(title="Spotify Music Discovery")
app.add_middleware(SessionMiddleware, secret_key=APP_SECRET_KEY)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

templates = Jinja2Templates(directory="frontend/templates")

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(recommendations.router, prefix="/recommendations", tags=["recommendations"])
app.include_router(playlists.router, prefix="/playlists", tags=["playlists"])
app.include_router(concerts.router, prefix="/concerts", tags=["concerts"])
app.include_router(stats.router, prefix="/stats", tags=["stats"])
app.include_router(hemlok.router, prefix="/hemlok", tags=["hemlok"])


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")
