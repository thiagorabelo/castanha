"""Files generated for the attachment tests, with metadata in every place of FR-028."""

import io
import zlib

import pikepdf
from pikepdf import Array, Dictionary, Name, String
from PIL import Image, ImageCms, PngImagePlugin

SECRET = "JOAO-SECRETO"  # must never survive the cleaning
VISIBLE = "PROPOSTA-VISIVEL"  # must always survive

XMP = (
    '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/">'
    f"<creator>{SECRET}</creator></x:xmpmeta><?xpacket end='w'?>"
).encode()


# --- Images ---------------------------------------------------------------------------------


def _exif(orientation=1):
    exif = Image.Exif()
    exif[0x0112] = orientation
    exif[0x013B] = SECRET  # Artist
    exif.get_ifd(0x8769)[0x9286] = SECRET.encode()  # UserComment
    exif.get_ifd(0x8825).update({1: "S", 2: (5.0, 5.0, 20.0), 3: "W", 4: (42.0, 48.0, 0.0)})  # GPS
    return exif


def picture(size=(40, 20)):
    """Left half red, right half blue, so that a rotation is noticeable."""
    image = Image.new("RGB", size, "red")
    image.paste("blue", (size[0] // 2, 0, size[0], size[1]))
    return image


def image(fmt="JPEG", *, orientation=1, **options):
    out = io.BytesIO()
    options |= {
        "exif": _exif(orientation),
        "icc_profile": ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes(),
    }
    if fmt == "PNG":
        info = PngImagePlugin.PngInfo()
        info.add_text("Author", SECRET)
        info.add_itxt("XML:com.adobe.xmp", XMP.decode())
        options["pnginfo"] = info
    else:
        options["xmp"] = XMP
    if fmt == "JPEG":
        options["comment"] = SECRET.encode()
    picture().save(out, fmt, **options)
    return out.getvalue()


def plain_image(fmt="PNG", size=(8, 8)):
    out = io.BytesIO()
    Image.new("RGB", size, "green").save(out, fmt)
    return out.getvalue()


def animated_webp():
    out = io.BytesIO()
    frames = [Image.new("RGB", (8, 8), color) for color in ("red", "blue", "green")]
    frames[0].save(out, "WEBP", save_all=True, append_images=frames[1:], duration=100, xmp=XMP)
    return out.getvalue()


# --- Videos (headers are enough: their content is never parsed) ----------------------------

MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00\x00\x00\x08free" * 8
MOV = b"\x00\x00\x00\x14ftypqt  \x00\x00\x02\x00qt  " + b"\x00\x00\x00\x08wide" * 8
WEBM = (
    b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\xf7\x81\x01\x42\xf2\x81\x04\x42\xf3\x81\x08"
    b"\x42\x82\x84webm\x42\x87\x81\x02\x42\x85\x81\x02" + b"\x00" * 32
)

# --- PDF ------------------------------------------------------------------------------------


def _page(pdf, text=VISIBLE):
    pdf.add_blank_page(page_size=(200, 200))
    page = pdf.pages[-1]
    page.obj.Resources = Dictionary(
        Font=Dictionary(
            F1=pdf.make_indirect(
                Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)
            )
        )
    )
    page.obj.Contents = pdf.make_stream(f"BT /F1 12 Tf 10 100 Td ({text}) Tj ET".encode())
    return page.obj


def _save(pdf, **options):
    out = io.BytesIO()
    pdf.save(out, **options)
    return out.getvalue()


def pdf(text=VISIBLE, pages=1):
    document = pikepdf.new()
    for _ in range(pages):
        _page(document, text)
    return _save(document)


def blank_pdf():
    document = pikepdf.new()
    document.add_blank_page()
    return _save(document)


def _add_signature(document, page):
    signature = document.make_indirect(
        Dictionary(
            Type=Name.Sig,
            Filter=Name("/Adobe.PPKLite"),
            Name=String(SECRET),
            Reason=String(SECRET),
            ByteRange=Array([0, 1, 2, 3]),
            Contents=String(SECRET.encode()),
        )
    )
    stamp = document.make_stream(
        f"BT ({VISIBLE}-CARIMBO) Tj ET".encode(),
        Type=Name.XObject,
        Subtype=Name.Form,
        BBox=Array([0, 0, 50, 20]),
    )
    field = document.make_indirect(
        Dictionary(
            Type=Name.Annot,
            Subtype=Name.Widget,
            FT=Name.Sig,
            T=String("Assinatura1"),
            V=signature,
            Rect=Array([0, 0, 50, 20]),
            AP=Dictionary(N=stamp),
        )
    )
    page.Annots = Array([*page.get("/Annots", []), field])
    document.Root.AcroForm = Dictionary(Fields=Array([field]), SigFlags=3)
    document.Root.Perms = Dictionary(DocMDP=signature)
    document.Root.DSS = Dictionary(
        Certs=Array([document.make_stream(f"certificate of {SECRET}".encode())])
    )


def signed_pdf():
    document = pikepdf.new()
    _add_signature(document, _page(document))
    return _save(document)


def _embedded_jpeg(document, *, flate=False):
    data = image("JPEG")
    filters = Name.DCTDecode
    if flate:
        data, filters = zlib.compress(data), Array([Name.FlateDecode, Name.DCTDecode])
    stream = document.make_stream(b"")
    stream.write(data, filter=filters)
    for key, value in {
        "/Type": Name.XObject,
        "/Subtype": Name.Image,
        "/Width": 40,
        "/Height": 20,
        "/ColorSpace": Name.DeviceRGB,
        "/BitsPerComponent": 8,
        "/Metadata": document.make_stream(XMP),
    }.items():
        stream[key] = value
    return stream


def _jpeg2000_box(kind, payload):
    return (len(payload) + 8).to_bytes(4, "big") + kind + payload


def _embedded_jpeg2000(document):
    data = (
        _jpeg2000_box(b"jP  ", b"\r\n\x87\n")
        + _jpeg2000_box(b"xml ", SECRET.encode())
        + _jpeg2000_box(b"uuid", b"0" * 16 + SECRET.encode())
        + _jpeg2000_box(b"jp2c", VISIBLE.encode())
    )
    stream = document.make_stream(b"")
    stream.write(data, filter=Name.JPXDecode)
    stream.Type, stream.Subtype = Name.XObject, Name.Image
    return stream


def pdf_with_everything():
    """Metadata in all the places of FR-028 and research R5, and visible content next to them."""
    document = pikepdf.new()
    page = _page(document)
    document.docinfo.Author = String(SECRET)
    document.docinfo.Producer = String(SECRET)
    document.Root.Metadata = document.make_stream(XMP, Type=Name.Metadata, Subtype=Name.XML)
    page.Metadata = document.make_stream(XMP)
    page.PieceInfo = Dictionary(App=Dictionary(Private=String(SECRET)))
    page.AA = Dictionary(O=Dictionary(S=Name.JavaScript, JS=String(SECRET)))
    page.Resources.XObject = Dictionary(
        Im1=_embedded_jpeg(document),
        Im2=_embedded_jpeg(document, flate=True),
        Im3=_embedded_jpeg2000(document),
    )

    attached = document.make_indirect(
        Dictionary(
            Type=Name.Filespec,
            F=String(f"{SECRET}.txt"),
            UF=String(f"{SECRET}.txt"),
            EF=Dictionary(F=document.make_stream(SECRET.encode())),
        )
    )
    document.Root.Names = Dictionary(
        EmbeddedFiles=Dictionary(Names=Array([String(SECRET), attached])),
        JavaScript=Dictionary(
            Names=Array([String("x"), Dictionary(S=Name.JavaScript, JS=String(SECRET))])
        ),
    )
    document.Root.OpenAction = Dictionary(S=Name.JavaScript, JS=String(SECRET))
    rect = Array([10, 10, 30, 30])
    page.Annots = Array(
        [
            # direct and indirect annotations
            Dictionary(
                Type=Name.Annot,
                Subtype=Name.Text,
                Rect=rect,
                T=String(SECRET),
                Contents=String(f"{VISIBLE}-NOTA"),
            ),
            document.make_indirect(
                Dictionary(Type=Name.Annot, Subtype=Name.Highlight, Rect=rect, T=String(SECRET))
            ),
            document.make_indirect(
                Dictionary(
                    Type=Name.Annot,
                    Subtype=Name.FileAttachment,
                    Rect=rect,
                    T=String(SECRET),
                    FS=attached,
                )
            ),
            document.make_indirect(
                Dictionary(
                    Type=Name.Annot,
                    Subtype=Name.Link,
                    Rect=rect,
                    A=document.make_indirect(
                        Dictionary(S=Name.JavaScript, JS=document.make_stream(SECRET.encode()))
                    ),
                )
            ),
        ]
    )
    _add_signature(document, page)
    return _save(document)


def password_pdf():
    document = pikepdf.new()
    _page(document)
    return _save(document, encryption=pikepdf.Encryption(user="senha", owner="dona"))


def restricted_pdf():
    """Opens without a password, with usage restrictions only."""
    document = pikepdf.new()
    _page(document)
    document.docinfo.Author = String(SECRET)
    return _save(
        document,
        encryption=pikepdf.Encryption(
            user="", owner="dona", allow=pikepdf.Permissions(extract=False)
        ),
    )


def bytes_of_pdf(data):
    """The whole document without compression, to search for text in any encoding."""
    with pikepdf.open(io.BytesIO(data)) as document:
        for obj in document.objects:
            if isinstance(obj, pikepdf.Stream) and obj.get("/Filter") == Name.FlateDecode:
                obj.write(obj.read_bytes())
        return _save(
            document,
            compress_streams=False,
            object_stream_mode=pikepdf.ObjectStreamMode.disable,
        )


def mentions(data, text):
    return any(text.encode(encoding) in data for encoding in ("latin-1", "utf-16-be", "utf-16-le"))
