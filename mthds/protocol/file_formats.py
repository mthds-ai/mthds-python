"""The file-format tokens the standard defines at MTHDS `11.2.0` — mirrors `docs/spec/mthds-format.md`, "File Formats".

A file-valued site — a concept whose refinement chain reaches `native.Document`, `native.Image` or
`native.Audio`, a structure field or an input slot holding one — may declare `file_formats`, a
list of the tokens below, saying which formats a file there may be. The site's effective list
reaches a consumer on the input-form and output-form descriptors' `document`, `image` and `audio`
nodes (`mthds.protocol.input_form`), as the accept-list a renderer may narrow its file picker to.

The table is closed: the tokens are compared exactly and nothing else is a format token, so a
descriptor carrying another value fails the parse there, as a `format` outside `ContractFormat`
does. Each token belongs to one file class (`FileClass`), the kind of file it names, and maps to
the media types a file in that format carries, the first being the one a producer writes in a
value's `mime_type`. A site takes the tokens its own class takes (`FILE_CLASS_TAKES`): an image
site image formats, an audio site audio formats, and a document site document formats and image
formats, since a document often arrives as a picture of its pages.

A media type is compared by its type and subtype, ignoring letter case and any parameter, so
`Application/PDF` and `text/csv; charset=utf-8` are a `pdf` and a `csv` (`file_format_of_media_type`).
A token names a container, never a codec: an Ogg file is an `ogg` whatever it holds, and
`audio/opus` and `audio/vorbis`, which name codecs, name no format. `application/octet-stream` and
a missing media type say nothing about the format, and are of unknown type.

Which file class a site belongs to, and how a list resolves along `refines` and is replaced by a
field's or a slot's own, is the standard's to say and the producer's to compute: the descriptors
carry each site's effective list, and nothing here walks a concept.
"""

from __future__ import annotations

from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping


class FileClass(StrEnum):
    """The file classes of a file-valued site, by the native its concept's refinement chain reaches."""

    DOCUMENT = "document"
    """A document-valued site: `native.Document`, or a concept refining it."""
    IMAGE = "image"
    """An image-valued site: `native.Image`, or a concept refining it."""
    AUDIO = "audio"
    """An audio-valued site: `native.Audio`, or a concept refining it."""

    @property
    def takes(self) -> tuple[FileClass, ...]:
        """The classes of format a site of this class takes: a document site takes image formats too."""
        match self:
            case FileClass.DOCUMENT:
                return (FileClass.DOCUMENT, FileClass.IMAGE)
            case FileClass.IMAGE:
                return (FileClass.IMAGE,)
            case FileClass.AUDIO:
                return (FileClass.AUDIO,)

    @property
    def formats(self) -> tuple[FileFormat, ...]:
        """The formats of this class, in table order."""
        return tuple(file_format for file_format in FileFormat if file_format.file_class is self)


class FileFormat(StrEnum):
    """The format tokens, in the standard's table order: the document formats, the image formats, then the audio formats."""

    PDF = "pdf"
    """A PDF document."""
    DOCX = "docx"
    """A Word document."""
    XLSX = "xlsx"
    """An Excel workbook."""
    PPTX = "pptx"
    """A PowerPoint presentation."""
    CSV = "csv"
    """Comma-separated values."""
    TXT = "txt"
    """Plain text."""
    MD = "md"
    """Markdown text."""
    HTML = "html"
    """An HTML page."""
    PNG = "png"
    """A PNG image."""
    JPEG = "jpeg"
    """A JPEG image."""
    WEBP = "webp"
    """A WebP image."""
    GIF = "gif"
    """A GIF image."""
    SVG = "svg"
    """An SVG drawing."""
    MP3 = "mp3"
    """An MP3 recording."""
    WAV = "wav"
    """A WAV recording."""
    M4A = "m4a"
    """An MPEG-4 audio recording."""
    OGG = "ogg"
    """An Ogg audio recording, whatever its codec, such as Opus or Vorbis."""

    @property
    def file_class(self) -> FileClass:
        """The class of file the token names."""
        match self:
            case (
                FileFormat.PDF
                | FileFormat.DOCX
                | FileFormat.XLSX
                | FileFormat.PPTX
                | FileFormat.CSV
                | FileFormat.TXT
                | FileFormat.MD
                | FileFormat.HTML
            ):
                return FileClass.DOCUMENT
            case FileFormat.PNG | FileFormat.JPEG | FileFormat.WEBP | FileFormat.GIF | FileFormat.SVG:
                return FileClass.IMAGE
            case FileFormat.MP3 | FileFormat.WAV | FileFormat.M4A | FileFormat.OGG:
                return FileClass.AUDIO

    @property
    def media_types(self) -> tuple[str, ...]:
        """The media types a file in this format carries, lowercase: the first is the one a producer writes in `mime_type`."""
        match self:
            case FileFormat.PDF:
                return ("application/pdf",)
            case FileFormat.DOCX:
                return ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",)
            case FileFormat.XLSX:
                return ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",)
            case FileFormat.PPTX:
                return ("application/vnd.openxmlformats-officedocument.presentationml.presentation",)
            case FileFormat.CSV:
                return ("text/csv",)
            case FileFormat.TXT:
                return ("text/plain",)
            case FileFormat.MD:
                return ("text/markdown",)
            case FileFormat.HTML:
                return ("text/html",)
            case FileFormat.PNG:
                return ("image/png",)
            case FileFormat.JPEG:
                return ("image/jpeg", "image/jpg")
            case FileFormat.WEBP:
                return ("image/webp",)
            case FileFormat.GIF:
                return ("image/gif",)
            case FileFormat.SVG:
                return ("image/svg+xml",)
            case FileFormat.MP3:
                return ("audio/mpeg", "audio/mp3")
            case FileFormat.WAV:
                return ("audio/wav", "audio/x-wav", "audio/wave", "audio/vnd.wave")
            case FileFormat.M4A:
                return ("audio/mp4", "audio/x-m4a", "audio/m4a")
            case FileFormat.OGG:
                return ("audio/ogg", "application/ogg")


DOCUMENT_FILE_FORMATS: Final[tuple[FileFormat, ...]] = FileClass.DOCUMENT.formats
"""The document formats, in table order."""

IMAGE_FILE_FORMATS: Final[tuple[FileFormat, ...]] = FileClass.IMAGE.formats
"""The image formats, in table order."""

AUDIO_FILE_FORMATS: Final[tuple[FileFormat, ...]] = FileClass.AUDIO.formats
"""The audio formats, in table order."""

FILE_FORMAT_CLASSES: Final[Mapping[FileFormat, FileClass]] = MappingProxyType({file_format: file_format.file_class for file_format in FileFormat})
"""The class of file each token names."""

FILE_FORMAT_MEDIA_TYPES: Final[Mapping[FileFormat, tuple[str, ...]]] = MappingProxyType(
    {file_format: file_format.media_types for file_format in FileFormat}
)
"""The media types of each token, the first being the one a producer writes in a value's `mime_type`."""

FILE_CLASS_TAKES: Final[Mapping[FileClass, tuple[FileClass, ...]]] = MappingProxyType({file_class: file_class.takes for file_class in FileClass})
"""The classes of format a site of each file class takes."""

UNKNOWN_MEDIA_TYPE: Final[str] = "application/octet-stream"
"""The media type that says only that a file is bytes: it names no format, and a file carrying it is of unknown type."""

_FORMAT_BY_MEDIA_TYPE: Final[Mapping[str, FileFormat]] = MappingProxyType(
    {media_type: file_format for file_format in FileFormat for media_type in file_format.media_types}
)


def is_file_format(token: str) -> bool:
    """Whether `token` is a format token this version defines, compared exactly: `PDF` and `.pdf` are not."""
    try:
        FileFormat(token)
    except ValueError:
        return False
    return True


def file_class_takes_format(token: str, file_class: FileClass) -> bool:
    """Whether a site of `file_class` takes the format `token`: `pdf` and `png` on a document site, `pdf` on no image site.

    Args:
        token: The format token as a `file_formats` list carries it.
        file_class: The class of the site the list rides.

    Returns:
        True when this version defines the token and a site of that class takes its class of format.
    """
    try:
        file_format = FileFormat(token)
    except ValueError:
        return False
    return file_format.file_class in file_class.takes


def file_format_of_media_type(media_type: str | None) -> FileFormat | None:
    """The format a file of `media_type` is in, comparing its type and subtype, ignoring case and any parameter.

    `text/csv; charset=utf-8` is a `csv` and `Application/PDF` a `pdf`. A missing or empty media type
    and `application/octet-stream` are of unknown type, and a media type no token lists, such as
    `audio/opus`, names no format: both give `None`, which is in none of a site's formats.

    Args:
        media_type: The media type a value's `mime_type`, an HTTP `Content-Type` or a reading of the bytes gives.

    Returns:
        The format, or `None` when the media type names none.
    """
    if media_type is None:
        return None
    essence = media_type.split(";", 1)[0].strip().lower()
    if not essence or essence == UNKNOWN_MEDIA_TYPE:
        return None
    return _FORMAT_BY_MEDIA_TYPE.get(essence)
