from typing import Iterator, Optional

from .clients import get_spotify, get_ytm
from .config import MAX_TRACK_SECONDS, MIN_SIMILARITY
from .models import SpotifyTrack, TrackMetadata, YoutubeTrack
from .utils import extract_album_id, extract_track_id, extract_video_id, similarity



def score_tracks(tracks: list, query: str) -> list:
    """Score every track against the query and drop the poor matches."""
    for track in tracks: track.similarity = max(similarity(query, track.name), similarity(query, track.title))
    return [track for track in tracks if track.similarity >= MIN_SIMILARITY]


def spotify_search(query: str, max_duration: int = MAX_TRACK_SECONDS) -> list[SpotifyTrack]:
    """Accepts a Spotify track link or a free text search."""
    if not query: return []
    
    if track_id := extract_track_id(query):
        track = SpotifyTrack.from_track(get_spotify().track(track_id))
        track.similarity = 100  # a pasted link is an exact match
        return [track]

    items = get_spotify().search(q=query).get("tracks", {}).get("items", [])
    tracks = [SpotifyTrack.from_track(item) for item in items if item and item.get("type") == "track" and item.get("id")]
    tracks = [track for track in tracks if not track.duration or track.duration <= max_duration]
    return sorted(score_tracks(tracks, query), key=lambda track: -track.similarity)


def youtube_search(query: str, max_duration: int = MAX_TRACK_SECONDS) -> list[YoutubeTrack]:
    """Accepts a YouTube link or a free text search (YouTube Music's `get_song` gets blocked on servers, so links are searched by id)."""
    if not query: return []

    video_id = extract_video_id(query)

    tracks = []
    for result in get_ytm().search(video_id or query):
        result_type = result.get("resultType")
        if result_type not in ("song", "video"): continue

        track = YoutubeTrack.from_video(result, is_ytm=result_type == "song")
        if not track or not track.artists: continue
        if track.duration and track.duration > max_duration: continue
        tracks.append(track)

    if not video_id: tracks = score_tracks(tracks, query)
    return sorted(tracks, key=lambda track: (not track.is_ytm, -(track.similarity or 0)))

# this is experimental and not used by the web app yet
def best_youtube_match(track: SpotifyTrack, max_delta: int = 5) -> Optional[YoutubeTrack]:
    """The YouTube result closest in length to the Spotify track, YouTube Music songs first."""
    close = [v for v in youtube_search(track.name) if v.duration and abs(v.duration - track.duration) <= max_delta]
    return min(close, key=lambda v: (not v.is_ytm, abs(v.duration - track.duration)), default=None)


def spotify_album(album_url: str) -> Iterator[TrackMetadata]:
    """Not used by the web app yet, yields metadata for every album track that has a YouTube match."""
    if not (album_id := extract_album_id(album_url)): return

    spotify = get_spotify()
    album = spotify.album(album_id)
    page = album["tracks"]

    while page:
        for item in page["items"]:
            track = SpotifyTrack.from_track(item, album)
            if video := best_youtube_match(track): yield TrackMetadata.create(video=video, track=track)
        page = spotify.next(page) if page.get("next") else None
