"""Metadata removal (T041; FR-028, SC-013, research R5 and R13)."""

import io

import pikepdf
import pytest
from PIL import Image
from pypdf import PdfReader

from apps.attachments.detection import detect
from apps.attachments.stripping import MetadataNotRemovable, strip
from tests.fixtures import files


def clean(data):
    out, signature_removed = strip(io.BytesIO(data), detect(data).mime_type)
    return out.read(), signature_removed


def refusal(data):
    with pytest.raises(MetadataNotRemovable) as error:
        clean(data)
    assert (error.value.status, error.value.code) == (422, "metadata_not_removable")
    return error.value.message


# --- Images ---------------------------------------------------------------------------------


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_images_lose_every_metadata(fmt):
    original = files.image(fmt)
    assert Image.open(io.BytesIO(original)).getexif(), "the sample must have metadata"
    data, signature_removed = clean(original)
    assert not signature_removed
    image = Image.open(io.BytesIO(data))
    image.load()
    assert image.format == fmt and image.size == (40, 20)
    assert not image.getexif() and not image.getexif().get_ifd(0x8825)
    assert not {"exif", "xmp", "icc_profile", "comment", "Author"} & image.info.keys()
    assert not files.mentions(data, files.SECRET) and b"xmpmeta" not in data


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_orientation_is_applied_before_the_exif_is_dropped(fmt):
    image = Image.open(io.BytesIO(clean(files.image(fmt, orientation=6))[0])).convert("RGB")
    assert image.size == (20, 40)
    red, _, blue = image.getpixel((10, 5))
    assert red > 200 and blue < 60  # the left half is now on top


def test_transparency_survives():
    out = io.BytesIO()
    Image.new("RGBA", (4, 4), (255, 0, 0, 0)).convert("P").save(out, "PNG", transparency=0)
    image = Image.open(io.BytesIO(clean(out.getvalue())[0]))
    assert image.convert("RGBA").getpixel((0, 0))[3] == 0


def test_animation_survives():
    data, _ = clean(files.animated_webp())
    image = Image.open(io.BytesIO(data))
    assert image.n_frames == 3 and "xmp" not in image.info


def test_truncated_image_is_refused():
    data = files.image("JPEG")
    assert "corromp" in refusal(data[: len(data) // 2])
    noise = io.BytesIO()
    Image.effect_noise((64, 64), 80).save(noise, "PNG")
    assert "corromp" in refusal(noise.getvalue()[:-2000])


def test_huge_image_is_refused(monkeypatch):
    monkeypatch.setattr("apps.attachments.stripping.MAX_PIXELS", 100)
    assert "dimens" in refusal(files.image("PNG"))


# --- PDF ------------------------------------------------------------------------------------


def test_pdf_loses_every_metadata_and_keeps_the_visible_content():
    original = files.pdf_with_everything()
    assert files.mentions(files.bytes_of_pdf(original), files.SECRET)
    data, signature_removed = clean(original)
    assert signature_removed
    raw = files.bytes_of_pdf(data)
    assert not files.mentions(raw, files.SECRET)
    assert b"xmpmeta" not in raw and b"Exif" not in raw

    assert files.VISIBLE in PdfReader(io.BytesIO(data)).pages[0].extract_text()
    assert files.mentions(raw, f"{files.VISIBLE}-NOTA")  # the note itself
    assert files.mentions(raw, f"{files.VISIBLE}-CARIMBO")  # a visible stamp is content
    with pikepdf.open(io.BytesIO(data)) as document:
        assert "/Info" not in document.trailer
        root = document.Root
        assert not {"/Metadata", "/OpenAction", "/Perms", "/DSS"} & set(root.keys())
        page = document.pages[0].obj
        assert not {"/Metadata", "/PieceInfo", "/AA"} & set(page.keys())
        assert [annotation.Subtype for annotation in page.Annots].count("/FileAttachment") == 0
        field = root.AcroForm.Fields[0]
        assert field.T == "Assinatura1" and "/V" not in field
        images = page.Resources.XObject
        for name in ("/Im1", "/Im2"):
            jpeg = Image.open(io.BytesIO(images[name].read_raw_bytes()))
            jpeg.load()
            assert jpeg.size == (40, 20) and not jpeg.getexif()
        assert files.VISIBLE.encode() in images["/Im3"].read_raw_bytes()


def test_embedded_jpeg_is_not_recompressed():
    document = pikepdf.open(io.BytesIO(files.pdf_with_everything()))
    before = Image.open(io.BytesIO(document.pages[0].Resources.XObject.Im1.read_raw_bytes()))
    cleaned = pikepdf.open(io.BytesIO(clean(files.pdf_with_everything())[0]))
    after = Image.open(io.BytesIO(cleaned.pages[0].Resources.XObject.Im1.read_raw_bytes()))
    assert before.tobytes() == after.tobytes()


def test_signature_notice_only_for_signed_files():
    assert clean(files.signed_pdf())[1] is True
    assert clean(files.pdf())[1] is False


def test_pdf_with_usage_restrictions_is_accepted():
    data, _ = clean(files.restricted_pdf())
    with pikepdf.open(io.BytesIO(data)) as document:
        assert not document.is_encrypted
    assert not files.mentions(files.bytes_of_pdf(data), files.SECRET)


def test_pdf_with_password_is_refused():
    message = refusal(files.password_pdf())
    assert "senha" in message and "envie de novo" in message


def test_corrupted_pdf_is_refused():
    assert "corromp" in refusal(b"%PDF-1.7\n" + b"lixo" * 50)


def test_refused_when_the_check_still_finds_metadata(monkeypatch):
    """The cleaned file is opened again and checked (research R13)."""
    real = pikepdf.Pdf.save

    def save_with_author(self, *args, **kwargs):
        self.docinfo.Author = files.SECRET
        return real(self, *args, **kwargs)

    original = files.pdf()
    monkeypatch.setattr(pikepdf.Pdf, "save", save_with_author)
    assert "metadados" in refusal(original)
