import pytest

from mthds.protocol.file_formats import (
    AUDIO_FILE_FORMATS,
    DOCUMENT_FILE_FORMATS,
    FILE_CLASS_TAKES,
    FILE_FORMAT_CLASSES,
    FILE_FORMAT_MEDIA_TYPES,
    IMAGE_FILE_FORMATS,
    FileClass,
    FileFormat,
    file_class_takes_format,
    file_format_of_media_type,
    is_file_format,
)


class TestProtocolFileFormats:
    def test_the_tokens_are_the_ones_pinned_at_11_2_0(self):
        """Pinned deliberately: the token table copies "File Formats" of the standard's `.mthds` format page, in its order."""
        assert [token.value for token in FileFormat] == [
            "pdf",
            "docx",
            "xlsx",
            "pptx",
            "csv",
            "txt",
            "md",
            "html",
            "png",
            "jpeg",
            "webp",
            "gif",
            "svg",
            "mp3",
            "wav",
            "m4a",
            "ogg",
        ]
        assert [file_class.value for file_class in FileClass] == ["document", "image", "audio"]
        assert [token.value for token in DOCUMENT_FILE_FORMATS] == ["pdf", "docx", "xlsx", "pptx", "csv", "txt", "md", "html"]
        assert [token.value for token in IMAGE_FILE_FORMATS] == ["png", "jpeg", "webp", "gif", "svg"]
        assert [token.value for token in AUDIO_FILE_FORMATS] == ["mp3", "wav", "m4a", "ogg"]
        assert list(FILE_FORMAT_CLASSES) == list(FileFormat)
        assert {token: file_class.value for token, file_class in FILE_FORMAT_CLASSES.items()} == {
            **dict.fromkeys(DOCUMENT_FILE_FORMATS, "document"),
            **dict.fromkeys(IMAGE_FILE_FORMATS, "image"),
            **dict.fromkeys(AUDIO_FILE_FORMATS, "audio"),
        }

    def test_every_token_maps_to_the_standards_media_types(self):
        """Each token's media types copy its row, the first being the one a producer writes in `mime_type`."""
        assert {token.value: list(media_types) for token, media_types in FILE_FORMAT_MEDIA_TYPES.items()} == {
            "pdf": ["application/pdf"],
            "docx": ["application/vnd.openxmlformats-officedocument.wordprocessingml.document"],
            "xlsx": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
            "pptx": ["application/vnd.openxmlformats-officedocument.presentationml.presentation"],
            "csv": ["text/csv"],
            "txt": ["text/plain"],
            "md": ["text/markdown"],
            "html": ["text/html"],
            "png": ["image/png"],
            "jpeg": ["image/jpeg", "image/jpg"],
            "webp": ["image/webp"],
            "gif": ["image/gif"],
            "svg": ["image/svg+xml"],
            "mp3": ["audio/mpeg", "audio/mp3"],
            "wav": ["audio/wav", "audio/x-wav", "audio/wave", "audio/vnd.wave"],
            "m4a": ["audio/mp4", "audio/x-m4a", "audio/m4a"],
            "ogg": ["audio/ogg", "application/ogg"],
        }

    def test_each_file_class_takes_the_formats_the_standard_names(self):
        """A document site takes document and image formats, an image site image formats, an audio site audio formats."""
        assert {file_class.value: [taken.value for taken in takes] for file_class, takes in FILE_CLASS_TAKES.items()} == {
            "document": ["document", "image"],
            "image": ["image"],
            "audio": ["audio"],
        }

    @pytest.mark.parametrize(
        ("token", "file_class", "takes"),
        [
            pytest.param("pdf", FileClass.DOCUMENT, True, id="pdf-on-a-document"),
            pytest.param("jpeg", FileClass.DOCUMENT, True, id="jpeg-on-a-document"),
            pytest.param("mp3", FileClass.DOCUMENT, False, id="mp3-on-a-document"),
            pytest.param("png", FileClass.IMAGE, True, id="png-on-an-image"),
            pytest.param("pdf", FileClass.IMAGE, False, id="pdf-on-an-image"),
            pytest.param("ogg", FileClass.AUDIO, True, id="ogg-on-an-audio"),
            pytest.param("png", FileClass.AUDIO, False, id="png-on-an-audio"),
            pytest.param("ogg", FileClass.DOCUMENT, False, id="ogg-on-a-document"),
            pytest.param("PDF", FileClass.DOCUMENT, False, id="a-token-in-capitals"),
            pytest.param("rtf", FileClass.DOCUMENT, False, id="an-unknown-token"),
        ],
    )
    def test_a_site_takes_the_tokens_of_its_class(self, token: str, file_class: FileClass, takes: bool):
        """`file_class_takes_format` answers from the table, and a token this version does not define is taken nowhere."""
        assert file_class_takes_format(token, file_class) is takes

    @pytest.mark.parametrize(
        ("token", "is_token"),
        [
            pytest.param("pdf", True, id="pdf"),
            pytest.param("ogg", True, id="ogg"),
            pytest.param("PDF", False, id="capitals"),
            pytest.param(".pdf", False, id="an-extension"),
            pytest.param("application/pdf", False, id="a-media-type"),
            pytest.param("opus", False, id="a-codec"),
            pytest.param("", False, id="empty"),
        ],
    )
    def test_tokens_are_compared_exactly(self, token: str, is_token: bool):
        """Nothing but the table's tokens, spelled exactly, is a format token."""
        assert is_file_format(token) is is_token

    @pytest.mark.parametrize(
        ("media_type", "file_format"),
        [
            pytest.param("application/pdf", FileFormat.PDF, id="pdf"),
            pytest.param("Application/PDF", FileFormat.PDF, id="letter-case-ignored"),
            pytest.param("text/csv; charset=utf-8", FileFormat.CSV, id="a-parameter-ignored"),
            pytest.param(" text/html ;charset=UTF-8", FileFormat.HTML, id="spaces-around-the-type"),
            pytest.param("image/jpg", FileFormat.JPEG, id="a-name-in-common-use"),
            pytest.param("audio/x-wav", FileFormat.WAV, id="another-wav-name"),
            pytest.param("audio/mp4", FileFormat.M4A, id="m4a"),
            pytest.param("application/ogg", FileFormat.OGG, id="an-ogg-of-any-content"),
            pytest.param("audio/opus", None, id="a-codec-names-no-format"),
            pytest.param("audio/vorbis", None, id="another-codec"),
            pytest.param("application/zip", None, id="a-type-no-token-lists"),
            pytest.param("application/octet-stream", None, id="bytes-are-of-unknown-type"),
            pytest.param("Application/Octet-Stream; x=1", None, id="bytes-in-any-spelling"),
            pytest.param("", None, id="an-empty-type"),
            pytest.param(None, None, id="no-type"),
        ],
    )
    def test_a_media_type_reads_as_its_format(self, media_type: str | None, file_format: FileFormat | None):
        """A media type is compared by type and subtype, ignoring case and parameters; an unknown type is in no format."""
        assert file_format_of_media_type(media_type) == file_format
