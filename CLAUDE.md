# Spotify Music Discovery App

A local web app that suggests new music based on Spotify listening history and library, creates playlists from those suggestions, and alerts the user to concerts near Mansfield, MA.

## Tech Stack
- **Backend**: Python, FastAPI, spotipy
- **Frontend**: Plain HTML/CSS/JS (served by FastAPI via Jinja2 templates)
- **APIs**: Spotify Web API, Ticketmaster Discovery API

## Project Structure
```
Spotify-App/
├── backend/
│   ├── main.py                        # FastAPI app entry point — run this to start the server
│   ├── config.py                      # Loads .env and exposes settings
│   ├── requirements.txt               # Python dependencies
│   ├── routes/
│   │   ├── auth.py                    # Spotify OAuth login + callback
│   │   ├── recommendations.py         # Music recommendation endpoints
│   │   ├── playlists.py               # Playlist creation endpoints
│   │   └── concerts.py                # Concert alert endpoints
│   └── services/
│       ├── spotify_service.py         # All Spotify API calls
│       ├── recommendation_service.py  # Recommendation logic
│       └── concert_service.py         # Ticketmaster API calls
├── frontend/
│   ├── templates/index.html           # Single-page app UI
│   └── static/
│       ├── css/style.css
│       └── js/app.js                  # Fetch calls to backend API
├── .env                               # API keys — never commit this
├── .env.example                       # Safe template for .env
└── CLAUDE.md                          # This file
```

## Running the App
```bash
cd ~/Claude_Code/Projects/Spotify-App
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```
Then open http://127.0.0.1:8000 in a browser.

## Environment Variables (.env)
- `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` — from developer.spotify.com
- `SPOTIFY_REDIRECT_URI` — must be `http://127.0.0.1:8000/auth/callback`
- `TICKETMASTER_API_KEY` — from developer.ticketmaster.com (free)
- `CONCERT_RADIUS_MILES` — defaults to 50
- `APP_SECRET_KEY` — any random string for session encryption

## Spotify Data Sources
The app pulls from these endpoints to build a picture of the user's taste:
- Recently played tracks (last 50)
- Top tracks: short-term, medium-term, long-term (up to 50 each)
- Top artists: short-term, medium-term, long-term (up to 50 each)
- Saved albums (full library, paginated)

## Concert Alerts
- Location: Mansfield, MA (configurable via CONCERT_RADIUS_MILES)
- Provider: Ticketmaster Discovery API
- Searches for upcoming events for each of the user's top artists within the radius

## Key Constraints
- This is a single-user local app — no multi-user auth needed
- Spotify token is cached in `.spotify_cache` (auto-managed by spotipy)
- Never commit `.env` or `.spotify_cache`
