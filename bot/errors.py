import traceback
import sys


class CowMusicError(Exception):
    def __init__(self, message, original_error=None):
        self.message = message
        self.original_error = original_error
        super().__init__(self.message)


class VoiceError(CowMusicError):
    pass


class QueueError(CowMusicError):
    pass


class TrackError(CowMusicError):
    pass


class SourceError(CowMusicError):
    pass


class SpotifyError(CowMusicError):
    pass


class YouTubeError(CowMusicError):
    pass


class PermissionError_(CowMusicError):
    pass


class PlayerError(CowMusicError):
    pass


class DatabaseError(CowMusicError):
    pass


class ConfigError(CowMusicError):
    pass


def get_full_error_info(exception):
    error_info = {
        "type": type(exception).__name__,
        "message": str(exception),
        "traceback": "".join(
            traceback.format_exception(type(exception), exception, exception.__traceback__)
        ),
    }
    return error_info


def format_error_for_user(exception):
    if isinstance(exception, VoiceError):
        return f":microphone2: Voice Error: {exception.message}"
    elif isinstance(exception, QueueError):
        return f":notes: Queue Error: {exception.message}"
    elif isinstance(exception, TrackError):
        return f":musical_note: Track Error: {exception.message}"
    elif isinstance(exception, SourceError):
        return f":satellite: Source Error: {exception.message}"
    elif isinstance(exception, SpotifyError):
        return f":green_circle: Spotify Error: {exception.message}"
    elif isinstance(exception, YouTubeError):
        return f":red_circle: YouTube Error: {exception.message}"
    elif isinstance(exception, PermissionError_):
        return f":no_entry: Permission Error: {exception.message}"
    elif isinstance(exception, PlayerError):
        return f":control_knobs: Player Error: {exception.message}"
    elif isinstance(exception, DatabaseError):
        return f":floppy_disk: Database Error: {exception.message}"
    elif isinstance(exception, ConfigError):
        return f":wrench: Config Error: {exception.message}"
    else:
        return f":warning: An unexpected error occurred: {str(exception)}"
