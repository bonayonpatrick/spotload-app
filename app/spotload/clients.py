import os
import tempfile
from functools import cache

from spotipy import CacheFileHandler, Spotify, SpotifyClientCredentials
from ytmusicapi import YTMusic

from .config import REQUEST_TIMEOUT, SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET


@cache
def get_spotify() -> Spotify:
    """Created on first use so importing the app never needs credentials or network."""
    if not (SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET): raise RuntimeError("Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET.")
    cache_handler = CacheFileHandler(cache_path=os.path.join(tempfile.gettempdir(), "spotload.cache"))
    auth = SpotifyClientCredentials(client_id=SPOTIFY_CLIENT_ID, client_secret=SPOTIFY_CLIENT_SECRET, cache_handler=cache_handler)
    return Spotify(auth_manager=auth, requests_timeout=REQUEST_TIMEOUT, retries=3)


@cache
def get_ytm() -> YTMusic:
    return YTMusic()
