import base64

from mutagen import MutagenError
from mutagen.flac import Picture
from mutagen.id3 import APIC, COMM, ID3, TALB, TCON, TDRC, TIT2, TPE1, TPOS, TRCK, USLT, ID3NoHeaderError
from mutagen.oggopus import OggOpus

from .config import logger
from .utils import detect_image_mime

ID3_FRAMES = {
    "title": TIT2, 
    "artist": TPE1, 
    "album": TALB, 
    "track_number": TRCK, 
    "disc_number": TPOS, 
    "year": TDRC, 
    "genre": TCON
}

OPUS_KEYS = {
    "title": "title",
    "artist": "artist",
    "album": "album",
    "track_number": "tracknumber", 
    "disc_number": "discnumber",
    "year": "date", 
    "genre": "genre", 
    "lyrics": "lyrics", 
    "comment": "comment",
}


def bind_mp3(file_path: str, tags: dict):
    try: audio = ID3(file_path)
    except ID3NoHeaderError: audio = ID3()
    audio.clear()

    for key, val in tags.items():
        if key == "album_art":
            audio.add(APIC(encoding=3, mime=detect_image_mime(val), type=3, desc="Cover", data=val))
        elif key == "lyrics":
            audio.add(USLT(encoding=3, lang="eng", desc="", text=val))
        elif key == "comment":
            audio.add(COMM(encoding=3, lang="eng", desc="", text=val))
        elif key in ID3_FRAMES:
            audio.add(ID3_FRAMES[key](encoding=3, text=val))

    audio.save(file_path, v2_version=3)


def bind_opus(file_path: str, tags: dict):
    audio = OggOpus(file_path)
    audio.clear()

    for key, val in tags.items():
        if key == "album_art":
            picture = Picture()
            picture.type = 3
            picture.desc = "Cover"
            picture.mime = detect_image_mime(val)
            picture.data = val
            audio["metadata_block_picture"] = base64.b64encode(picture.write()).decode("ascii")
        elif key in OPUS_KEYS:
            audio[OPUS_KEYS[key]] = val

    audio.save()


def write_tags(file_path: str, tags: dict, audio_type: str):
    """Tagging is best effort: if it fails the untagged file is still returned."""
    binders = {"mp3": bind_mp3, "opus": bind_opus}
    logger.info(f"Binding metadata to {audio_type.upper()}...")

    try: 
        binders[audio_type](file_path, tags)
    except (MutagenError, OSError) as e: 
        logger.warning(f"Could not write tags to {file_path}: {e}")
