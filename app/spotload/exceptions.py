class SpotloadError(Exception):
    """Base error. `status` is the HTTP status the API answers with."""
    status = 500


class InvalidPayload(SpotloadError): status = 400
class ConversionError(SpotloadError): status = 502
class DownloadError(SpotloadError): status = 502
