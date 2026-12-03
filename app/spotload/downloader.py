import os
import subprocess

from pathvalidate import sanitize_filename

from .config import DEFAULT_FORMAT, DOWNLOAD_TIMEOUT, logger
from .exceptions import DownloadError, InvalidPayload
from .models import TrackMetadata
from .tagging import write_tags


def build_filename(name: str, audio_type: str) -> str:
    """Sanitize only the name so a long title can't cut off the extension."""
    return f"{sanitize_filename(name or 'track', platform='universal', max_len=200) or 'track'}.{audio_type}"


def download_audio(download_url: str, metadata: TrackMetadata, directory: str, audio_type: str = DEFAULT_FORMAT) -> str:
    """Download `download_url` into `directory`, tag it and return the file path."""

    filename = build_filename(metadata.name, audio_type)
    filepath = os.path.join(directory, filename)
    command = [
        "aria2c", "--console-log-level=error", "--summary-interval=0", "--download-result=hide", "--allow-overwrite=true",
        "--auto-file-renaming=false", "--max-tries=3", "--connect-timeout=10", "--timeout=30", "-d", directory, "-o", filename, download_url,
    ]

    try: subprocess.run(command, check=True, capture_output=True, text=True, timeout=DOWNLOAD_TIMEOUT)
    except FileNotFoundError as e: raise DownloadError("aria2c is not installed") from e
    except subprocess.TimeoutExpired as e: raise DownloadError("Download timed out") from e
    except subprocess.CalledProcessError as e:
        logger.error(f"aria2c failed ({e.returncode}): {(e.stdout or '')[-500:]}")
        raise DownloadError("Failed to download file") from e
    
    if not os.path.isfile(filepath): raise DownloadError("Download file could not be created")

    write_tags(filepath, metadata.tags(), audio_type)
    logger.info(f"File saved to {filepath}")
    return filepath
