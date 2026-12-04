import re
from dataclasses import asdict, dataclass, fields
from typing import ClassVar, Optional

from .clients import get_ytm
from .config import logger
from .exceptions import InvalidPayload
from .utils import concat_comma, download_with_tries, parse_year, remove_extra_parentheses as clean


@dataclass
class Track:
    """Fields shared by Spotify and YouTube tracks."""
    ID_PATTERN: ClassVar[re.Pattern] = re.compile(r".+")

    id: str
    title: str
    artists: list[str]
    album: Optional[str] = None
    album_art_url: Optional[str] = None
    duration: Optional[int] = None

    similarity: Optional[int] = None

    @property
    def name(self) -> str:
        return f"{concat_comma(self.artists)} - {self.title}" if self.artists else self.title

    def json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, data):
        """Build a track from client data, rejecting anything malformed."""
        if not isinstance(data, dict): raise InvalidPayload(f"Invalid {cls.__name__}")
        track = cls(**{f.name: data.get(f.name) for f in fields(cls)})

        valid_id = isinstance(track.id, str) and cls.ID_PATTERN.fullmatch(track.id)
        valid_artists = isinstance(track.artists, list) and all(isinstance(a, str) for a in track.artists)
        if not (valid_id and valid_artists and isinstance(track.title, str) and track.title): raise InvalidPayload(f"Invalid {cls.__name__}")
        return track


@dataclass
class SpotifyTrack(Track):
    ID_PATTERN: ClassVar[re.Pattern] = re.compile(r"[A-Za-z0-9]{22}")

    popularity: Optional[int] = None
    track_number: Optional[int] = None
    disc_number: Optional[int] = None
    year: Optional[int] = None
    artist_url: Optional[str] = None

    @property
    def url(self) -> str:
        return f"https://open.spotify.com/track/{self.id}"

    @classmethod
    def from_track(cls, track: dict, album: Optional[dict] = None):
        """`album` is only needed for tracks of an album response, which don't embed their album."""
        album = album or track["album"]
        images = album.get("images") or []
        artists = track.get("artists") or []

        return cls(
            id=track["id"],
            title=clean(track["name"]), 
            artists=[clean(a["name"]) for a in artists],
            album=clean(album["name"]), 
            album_art_url=images[0]["url"] if images else None,
            duration=(track.get("duration_ms") or 0) // 1000, 
            popularity=track.get("popularity"),
            track_number=track.get("track_number"), 
            disc_number=track.get("disc_number"), 
            year=parse_year(album.get("release_date")),
            artist_url=((artists[0].get("external_urls") or {}).get("spotify") if artists else None),
        )


@dataclass
class YoutubeTrack(Track):
    ID_PATTERN: ClassVar[re.Pattern] = re.compile(r"[\w-]{11}")

    comment: Optional[str] = None
    is_ytm: bool = False

    def __post_init__(self):
        self.is_ytm = bool(self.is_ytm)
        self.comment = self.comment or self.id

    @property
    def url(self) -> str:
        return f"https://youtu.be/{self.id}"

    @property
    def lyrics(self) -> Optional[str]:
        """Lyrics are optional, so any failure of the unofficial API just means 'no lyrics'."""
        logger.info("Downloading lyrics...")
        try:
            ytm = get_ytm()
            lyrics_id = ytm.get_watch_playlist(self.id).get("lyrics")
            return (ytm.get_lyrics(lyrics_id) or {}).get("lyrics") if lyrics_id else None
        except Exception as e:
            logger.warning(f"Lyrics unavailable for {self.id}: {e}")
            return None

    @classmethod
    def from_video(cls, video: dict, is_ytm: bool = False):
        """Returns None for results that can't be used."""
        if not (video_id := video.get("videoId")) or not video.get("title"): return None

        thumbnails = video.get("thumbnails") or []
        album = video.get("album") or {}
        return cls(
            id=video_id, 
            title=clean(video["title"]), 
            duration=video.get("duration_seconds"), 
            is_ytm=is_ytm,
            artists=[clean(a["name"]) for a in video.get("artists") or [] if a.get("name")],
            album=clean(album["name"]) if album.get("name") else None,
            album_art_url=re.sub(r"=w\d+-h\d+", "=w640-h640", thumbnails[-1]["url"]) if thumbnails else None,  # FIXME: video thumbnails are 16:9
        )


@dataclass
class TrackMetadata:
    """What gets written to the file. Cover art and lyrics are only downloaded when `tags()` is called."""
    youtube: YoutubeTrack
    title: str
    artists: list[str]
    comment: str
    spotify: Optional[SpotifyTrack] = None
    album: Optional[str] = None
    album_art_url: Optional[str] = None
    genre: Optional[str] = None
    year: Optional[int] = None
    track_number: Optional[int] = None
    disc_number: Optional[int] = None

    @property
    def name(self) -> str:
        return f"{concat_comma(self.artists)} - {self.title}" if self.artists else self.title

    @classmethod
    def create(cls, video: YoutubeTrack, track: Optional[SpotifyTrack] = None, use_ytm_album: bool = False, use_ytm_title: bool = False):
        if not track:
            return cls(
                youtube=video, 
                title=video.title, 
                artists=video.artists, 
                album=video.album, 
                album_art_url=video.album_art_url, 
                comment=video.id
            )

        album_source = video if use_ytm_album else track

        return cls(
            youtube=video, 
            spotify=track, 
            title=video.title if use_ytm_title else track.title, 
            artists=track.artists,
            album=album_source.album or track.album, 
            album_art_url=album_source.album_art_url or track.album_art_url, 
            year=track.year,
            track_number=track.track_number, 
            disc_number=track.disc_number, 
            comment=f"{track.id}:{video.comment}",
        )

    def tags(self) -> dict:
        """Tags to write to the file, empty values are left out."""
        text = lambda value: None if value is None else str(value)
        tags = {
            "title": self.title,
            "album": self.album, 
            "album_art": download_with_tries(self.album_art_url), 
            "artist": self.artists, 
            "genre": self.genre,
            "year": text(self.year), 
            "track_number": text(self.track_number), 
            "disc_number": text(self.disc_number),
            "comment": self.comment, 
            "lyrics": self.youtube.lyrics,
        }
        return {key: value for key, value in tags.items() if value}
