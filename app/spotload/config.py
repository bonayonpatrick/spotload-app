import logging
import os
import sys

from dotenv import load_dotenv
load_dotenv()

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT, handlers=[logging.StreamHandler(sys.stdout)], force=True)
logger = logging.getLogger("spotload")

SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET")
if not (SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET): logger.warning("SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET are not set.")

CONVERTER_URL = os.environ.get("CONVERTER_URL", "https://spotload-convert.bonayonpatrick.workers.dev/")
ALLOWED_DOWNLOAD_HOSTS = tuple(h.strip().lower() for h in os.environ.get("ALLOWED_DOWNLOAD_HOSTS", "").split(",") if h.strip())

REQUEST_TIMEOUT = 10  # seconds, for every outgoing HTTP request
CONVERT_TIMEOUT = int(os.environ.get("CONVERT_TIMEOUT", 30))  # max seconds to wait for the converter
DOWNLOAD_TIMEOUT = int(os.environ.get("DOWNLOAD_TIMEOUT", 120))  # max seconds for aria2c
MAX_TRACK_SECONDS = 60 * 10  # search results longer than this are skipped

BITRATES = {"opus": ["128"], "mp3": ["320", "256", "128", "96", "64", "32"]}
DEFAULT_FORMAT = "opus"
DEFAULT_BITRATE = "128"
