import ipaddress
import re
import socket
import time
from typing import Optional
from urllib.parse import parse_qs, urlparse

import requests

from .config import REQUEST_TIMEOUT, logger

YOUTUBE_HOSTS = {"youtu.be", "youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
VIDEO_ID = re.compile(r"[\w-]{11}")
SPOTIFY_TRACK_URL = re.compile(r"(?:open\.spotify\.com/(?:intl-\w+/)?track/|spotify:track:)([A-Za-z0-9]{22})")
SPOTIFY_ALBUM_URL = re.compile(r"(?:open\.spotify\.com/(?:intl-\w+/)?album/|spotify:album:)([A-Za-z0-9]{22})")
DUPLICATE_PARENTHESES = re.compile(r"(.+?)\s\(\1\)")


def concat_comma(items: list[str]) -> str:
    """['A', 'B', 'C'] -> 'A, B and C'"""
    return "".join(items) if len(items) < 2 else f"{', '.join(items[:-1])} and {items[-1]}"


def remove_extra_parentheses(text: Optional[str]) -> str:
    """'Song (Song)' -> 'Song'"""
    return DUPLICATE_PARENTHESES.sub(r"\1", text or "")


def parse_year(date: Optional[str]) -> Optional[int]:
    """Spotify dates can be 'YYYY', 'YYYY-MM' or 'YYYY-MM-DD'."""
    return int(date[:4]) if date and date[:4].isdigit() else None


def extract_track_id(text: str) -> Optional[str]:
    return match.group(1) if (match := SPOTIFY_TRACK_URL.search(text)) else None


def extract_album_id(text: str) -> Optional[str]:
    return match.group(1) if (match := SPOTIFY_ALBUM_URL.search(text)) else None


def extract_video_id(url: str) -> Optional[str]:
    try: parsed = urlparse(url.strip())
    except ValueError: return None
    if parsed.hostname not in YOUTUBE_HOSTS: return None

    if parsed.hostname == "youtu.be": candidate = parsed.path.strip("/").split("/")[0]
    elif match := re.match(r"/(?:shorts|embed|live)/([\w-]+)", parsed.path): candidate = match.group(1)
    else: candidate = parse_qs(parsed.query).get("v", [""])[0]

    return candidate if VIDEO_ID.fullmatch(candidate) else None


# this is originally retry_on_fail method
def download_with_tries(url: str, retries: int = 3) -> Optional[bytes]:
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.content
        except requests.RequestException as e:
            logger.warning(f"Download failed ({attempt}/{retries}): {e}")
            if attempt < retries: time.sleep(attempt * 0.5)
    return None


def detect_image_mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG"): return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    return "image/jpeg"

from difflib import SequenceMatcher

def similarity(query: str, text: str) -> int:
    """0-100 for how close `text` is to `query`, ignoring case, punctuation and word order."""
    normalize = lambda s: " ".join(sorted(re.findall(r"\w+", s.lower())))
    return round(SequenceMatcher(None, normalize(query), normalize(text)).ratio() * 100)