import io
import json
import os
import shutil
import tempfile
from typing import Callable, Optional

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from .spotload.config import BITRATES, DEFAULT_BITRATE, DEFAULT_FORMAT, FALLBACK_MIN_SIMILARITY, logger
from .spotload.converter import convert
from .spotload.downloader import download_audio
from .spotload.exceptions import InvalidPayload, SpotloadError
from .spotload.models import SpotifyTrack, TrackMetadata, YoutubeTrack
from .spotload.search import spotify_search, youtube_search

app = Flask(__name__)


# ---------- helpers ----------

def get_payload(required: bool = True) -> dict:
    """The `payload` query parameter, a JSON object."""
    if not (raw := request.args.get("payload")):
        if required: raise InvalidPayload("Invalid Payload")
        return {}

    try: data = json.loads(raw)
    except json.JSONDecodeError as e: raise InvalidPayload("Invalid Payload") from e
    if not isinstance(data, dict): raise InvalidPayload("Invalid Payload")
    return data


def load_track(track_class: type, data) -> Optional[dict]:
    """Validate optional track data from the client, returns it normalized."""
    return track_class.from_json(data).json() if data else None


def run_search(search: Callable) -> tuple[str, list[dict], Optional[str]]:
    query = request.args.get("search", "").strip()[:200]
    logger.info(f"Searching for {query!r} using {search.__name__}...")
    try: return query, [track.json() for track in search(query)], None
    except Exception:
        logger.exception(f"Search failed for {query!r}")
        return query, [], "Search failed. Please try again."


def parse_format(value) -> str:
    audio_format = str(value or DEFAULT_FORMAT)
    if audio_format not in BITRATES: raise InvalidPayload("Unsupported format")
    return audio_format


def parse_bitrate(audio_format: str, value) -> str:
    bitrate = str(value or DEFAULT_BITRATE)
    if bitrate not in BITRATES[audio_format]: raise InvalidPayload("Unsupported bitrate")
    return bitrate


# ---------- pages ----------

@app.get("/")
def index():
    return render_template("main.html")


@app.get("/ping")
def ping():
    return ""


@app.get("/spotify_choose")
def spotify_choose():
    youtube_track = load_track(YoutubeTrack, get_payload(required=False).get("youtube_track"))
    query, tracks, error = run_search(spotify_search)
    show_fallback = bool(youtube_track) and not any((track["similarity"] or 0) >= FALLBACK_MIN_SIMILARITY for track in tracks)
    return render_template("spotify_choose.html", search_query=query, tracks=tracks, youtube_track=youtube_track, show_fallback=show_fallback, error=error)


@app.get("/youtube_choose")
def youtube_choose():
    spotify_track = load_track(SpotifyTrack, get_payload(required=False).get("spotify_track"))
    query, tracks, error = run_search(youtube_search)
    return render_template("youtube_choose.html", search_query=query, tracks=tracks, spotify_track=spotify_track, error=error)


@app.get("/build_song")
def build_song():
    payload = get_payload()
    youtube_track = load_track(YoutubeTrack, payload.get("youtube_track"))
    if not youtube_track: raise InvalidPayload("Missing YouTube track")

    spotify_track = load_track(SpotifyTrack, payload.get("spotify_track"))
    return render_template("build_song.html", youtube_track=youtube_track, spotify_track=spotify_track, bitrates=BITRATES)


# ---------- api ----------

@app.get("/convert")
def convert_route():
    payload = get_payload()
    if not payload.get("youtube_track"): raise InvalidPayload("Missing YouTube track")

    track = YoutubeTrack.from_json(payload["youtube_track"])
    audio_format = parse_format(payload.get("format"))
    bitrate = parse_bitrate(audio_format, payload.get("bitrate"))
    return jsonify(download_url=convert(track.url, audio_format, bitrate))


@app.get("/download")
def download_route():
    payload = get_payload()
    if not payload.get("youtube_track"): raise InvalidPayload("Missing YouTube track")
    if not payload.get("download_url"): raise InvalidPayload("No Download URL")

    youtube_track = YoutubeTrack.from_json(payload["youtube_track"])
    spotify_track = SpotifyTrack.from_json(payload["spotify_track"]) if payload.get("spotify_track") else None
    audio_format = parse_format(payload.get("format"))

    metadata = TrackMetadata.create(
        video=youtube_track, track=spotify_track,
        use_ytm_album=not payload.get("use_spot_album", True), use_ytm_title=not payload.get("use_spot_title", True),
    )

    # every request works in its own folder, so concurrent downloads can't clash and nothing piles up on disk
    directory = tempfile.mkdtemp(prefix="spotload_")
    try:
        filepath = download_audio(payload["download_url"], metadata, directory, audio_format)
        with open(filepath, "rb") as f: audio = io.BytesIO(f.read())
    finally:
        shutil.rmtree(directory, ignore_errors=True)

    return send_file(audio, as_attachment=True, download_name=os.path.basename(filepath))


# ---------- errors ----------

@app.errorhandler(SpotloadError)
def handle_spotload_error(error: SpotloadError):
    return jsonify(error=str(error)), error.status


@app.errorhandler(Exception)
def handle_unexpected_error(error: Exception):
    if isinstance(error, HTTPException): return error
    logger.exception("Unhandled error")
    return jsonify(error="Internal server error"), 500


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
