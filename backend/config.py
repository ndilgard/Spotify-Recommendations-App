from dotenv import load_dotenv
import os

load_dotenv()

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")
SPOTIFY_SCOPES = " ".join([
    "user-read-recently-played",
    "user-top-read",
    "user-library-read",
    "playlist-modify-public",
    "playlist-modify-private",
])

TICKETMASTER_API_KEY = os.getenv("TICKETMASTER_API_KEY")
BANDSINTOWN_APP_ID = os.getenv("BANDSINTOWN_APP_ID")
CONCERT_CITY = "Mansfield"
CONCERT_STATE = "MA"
CONCERT_RADIUS_MILES = int(os.getenv("CONCERT_RADIUS_MILES", "50"))

APP_SECRET_KEY = os.getenv("APP_SECRET_KEY", "dev-secret-key")

EMAIL_FROM = os.getenv("EMAIL_FROM", "")
EMAIL_TO = os.getenv("EMAIL_TO", "ndilgard@gmail.com")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = os.getenv("SMTP_PORT", "587")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
