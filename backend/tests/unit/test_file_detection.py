"""Type by content (T040; FR-012, SC-008)."""

import pytest

from apps.attachments.detection import UnsupportedType, detect
from tests.fixtures import files


@pytest.mark.parametrize(
    ("data", "mime_type", "kind", "extension"),
    [
        (files.pdf(), "application/pdf", "PDF", "pdf"),
        (files.plain_image("JPEG"), "image/jpeg", "IMAGE", "jpg"),
        (files.plain_image("PNG"), "image/png", "IMAGE", "png"),
        (files.plain_image("WEBP"), "image/webp", "IMAGE", "webp"),
        (files.MP4, "video/mp4", "VIDEO", "mp4"),
        (files.WEBM, "video/webm", "VIDEO", "webm"),
        (files.MOV, "video/quicktime", "VIDEO", "mov"),
    ],
)
def test_accepted(data, mime_type, kind, extension):
    found = detect(data)
    assert (found.mime_type, found.kind, found.extension) == (mime_type, kind, extension)


@pytest.mark.parametrize(
    "data",
    [
        b"<!DOCTYPE html><html><script>alert(1)</script></html>",
        b"  \n<html><body>%PDF-1.7</body></html>",
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"/>',
        b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 120,
        b"\x7fELF\x02\x01\x01" + b"\x00" * 60,
        b"#!/bin/sh\necho oi\n",
        b"PK\x03\x04" + b"\x00" * 60,
        b"GIF89a" + b"\x00" * 20,
        b"texto qualquer",
        b"",
    ],
)
def test_refused(data):
    with pytest.raises(UnsupportedType) as refusal:
        detect(data)
    assert (refusal.value.status, refusal.value.code) == (415, "unsupported_type")
    for accepted in ("PDF", "JPEG", "PNG", "WebP", "MP4", "WebM", "MOV"):
        assert accepted in refusal.value.message
