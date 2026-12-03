import time

import requests

from .config import CONVERT_TIMEOUT, CONVERTER_URL, REQUEST_TIMEOUT, logger
from .exceptions import ConversionError


def _get_json(url: str, **kwargs) -> dict:
    try:
        data = requests.get(url, timeout=REQUEST_TIMEOUT, **kwargs).json()
    except (requests.RequestException, ValueError) as e:
        raise ConversionError("Converter service unavailable") from e
    if not isinstance(data, dict): raise ConversionError("Invalid converter response")
    return data


def convert(url: str, audio_format: str, bitrate: str, max_wait: int = CONVERT_TIMEOUT) -> str:
    """Ask the converter service to convert `url` and return the download URL of the result."""
    logger.info(f"Converting {url} to {audio_format} ({bitrate})...")

    result = _get_json(CONVERTER_URL, params={"url": url, "format": audio_format, "bitrate": bitrate})
    if error := result.get("error"): raise ConversionError(str(error))
    if not (status_url := result.get("statusUrl")): raise ConversionError("Converter returned no status URL")

    deadline = time.monotonic() + max_wait
    while time.monotonic() < deadline:
        status = _get_json(status_url)
        if status.get("status") == "completed" and status.get("downloadUrl"): return status["downloadUrl"]
        if status.get("error") or status.get("status") in ("failed", "error"): raise ConversionError(str(status.get("error") or "Conversion failed"))

        logger.info(f"Progress: {status.get('progress')}")
        time.sleep(1)

    raise ConversionError("Conversion timed out")
