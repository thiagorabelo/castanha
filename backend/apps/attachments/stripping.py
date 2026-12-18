"""Removes the metadata of PDFs and images, or refuses the file (FR-028, research R5 and R13).

Whatever cannot be opened, cleaned and checked afterwards is refused, so nothing is stored dirty.
"""

import io

import pikepdf
from PIL import Image, ImageOps, ImageSequence

from config.errors import DomainError

IMAGE_FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
MAX_PIXELS = 100_000_000  # all the frames together; protects the memory of the server

CORRUPTED = (
    "O arquivo parece estar corrompido ou incompleto. Abra-o no seu computador, salve uma nova "
    "cópia e envie de novo."
)
PASSWORD = "O PDF tem senha. Salve uma cópia sem senha e envie de novo."  # noqa: S105
TOO_MANY_PIXELS = (
    "As dimensões da imagem são grandes demais. Reduza a largura e a altura e envie de novo."
)
LEFTOVERS = (
    "Não foi possível remover todos os metadados do arquivo. Exporte-o de novo, por exemplo com "
    '"Imprimir em PDF", e envie a nova cópia.'
)


class MetadataNotRemovable(DomainError):
    def __init__(self, message):
        super().__init__(422, "metadata_not_removable", message)


def strip(source, mime_type):
    """Returns (clean file, whether a digital signature was removed)."""
    if mime_type == "application/pdf":
        return _strip_pdf(source)
    return _strip_image(source, IMAGE_FORMATS[mime_type]), False


# --- Images ---------------------------------------------------------------------------------

_KEPT_IMAGE_INFO = {"transparency"}
_IMAGE_METADATA = {"exif", "xmp", "XML:com.adobe.xmp", "icc_profile", "comment", "photoshop"}


def _strip_image(source, fmt):
    try:
        with Image.open(source, formats=[fmt]) as image:
            frame_count = getattr(image, "n_frames", 1)
            if image.width * image.height * frame_count > MAX_PIXELS:
                raise MetadataNotRemovable(TOO_MANY_PIXELS)
            out = io.BytesIO()
            if fmt != "JPEG" and frame_count > 1:
                _save_animation(image, fmt, out)
            else:
                _save_picture(image, fmt, out)
        out.seek(0)
        with Image.open(out, formats=[fmt]) as result:
            result.load()
            dirty = (
                _IMAGE_METADATA & result.info.keys()
                or result.getexif()
                or getattr(result, "text", None)
            )
    except MetadataNotRemovable:
        raise
    except Image.DecompressionBombError as exc:
        raise MetadataNotRemovable(TOO_MANY_PIXELS) from exc
    except Exception as exc:  # the parsers raise many types for a broken file
        raise MetadataNotRemovable(CORRUPTED) from exc
    if dirty:
        raise MetadataNotRemovable(LEFTOVERS)
    out.seek(0)
    return out


def _without_info(image):
    image.info = {key: value for key, value in image.info.items() if key in _KEPT_IMAGE_INFO}
    return image


def _save_picture(image, fmt, out):
    image.load()  # raises if the file is truncated
    upright = ImageOps.exif_transpose(image)
    rotated = image.getexif().get(0x0112, 1) != 1
    options = {}
    if fmt == "JPEG":
        # The same compression tables when possible: no visible loss and a similar size.
        keep = not rotated and image.format == "JPEG"
        options = {"quality": "keep" if keep else 95}
        upright = image if keep else upright
    elif fmt == "WEBP":
        options = {"quality": 95}
    _without_info(upright).save(out, fmt, **options)


def _save_animation(image, fmt, out):
    loop = image.info.get("loop", 0)
    frames, durations = [], []
    for frame in ImageSequence.Iterator(image):
        durations.append(int(frame.info.get("duration", 0)))
        frames.append(_without_info(frame.copy()))
    options = {"quality": 95} if fmt == "WEBP" else {}
    frames[0].save(
        out, fmt, save_all=True, append_images=frames[1:], duration=durations, loop=loop, **options
    )


# --- PDF ------------------------------------------------------------------------------------

# Removed wherever they appear. /AF lists embedded files, /PieceInfo is private data of the
# authoring program, /CreatorInfo its name in a layer, and /XFA an XML form with its own metadata.
_PDF_KEYS = ("/Metadata", "/PieceInfo", "/AF", "/AA", "/CreatorInfo", "/XFA")
_ROOT_KEYS = ("/OpenAction", "/Perms", "/DSS", "/Collection")
_FILE_NAME_KEYS = ("/EF", "/UF", "/F", "/DOS", "/Mac", "/Unix", "/Desc")


def _strip_pdf(source):
    try:
        with pikepdf.open(source) as document:
            page_count = len(document.pages)
            if not page_count:
                raise MetadataNotRemovable(CORRUPTED)
            removed = _scrub(document)
            out = io.BytesIO()
            document.save(out, encryption=False)
        out.seek(0)
        with pikepdf.open(out) as result:
            dirty = len(result.pages) != page_count or _scrub(result)
    except MetadataNotRemovable:
        raise
    except pikepdf.PasswordError as exc:
        raise MetadataNotRemovable(PASSWORD) from exc
    except Exception as exc:  # the parsers raise many types for a broken file
        raise MetadataNotRemovable(CORRUPTED) from exc
    if dirty:
        raise MetadataNotRemovable(LEFTOVERS)
    out.seek(0)
    return out, "signature" in removed


def _scrub(document):
    """Removes all the metadata in place and tells what was found (nothing in a clean file).

    Objects that are no longer referenced are dropped when the document is saved.
    """
    found = set()

    def drop(container, key, what="metadata"):
        if key in container:
            del container[key]
            found.add(what)

    drop(document.trailer, "/Info")
    root = document.Root
    if "/DocMDP" in root.get("/Perms", {}):
        found.add("signature")
    for key in _ROOT_KEYS:
        drop(root, key)
    for key in ("/EmbeddedFiles", "/JavaScript"):
        drop(root.get("/Names", {}), key)

    for container in _containers(document):
        if isinstance(container, pikepdf.Array):
            _drop_file_annotations(container, found)
            continue
        for key in _PDF_KEYS:
            drop(container, key)
        if _is_signature(container.get("/V")):
            drop(container, "/V", "signature")
        if "/JS" in container:
            drop(container, "/JS")
        if "/EF" in container:
            for key in _FILE_NAME_KEYS:
                drop(container, key)
        # In a form field /T is the name of the field; in any other annotation, its author.
        if (
            "/T" in container
            and container.get("/Subtype") != "/Widget"
            and _is_annotation(container)
        ):
            drop(container, "/T")
        if isinstance(container, pikepdf.Stream) and _clean_image_stream(document, container):
            found.add("metadata")
    return found


def _containers(document):
    """Every dictionary, stream and array, including the ones written inside others."""
    for indirect in document.objects:
        pending = [indirect]
        while pending:
            container = pending.pop()
            if not isinstance(container, (pikepdf.Dictionary, pikepdf.Stream, pikepdf.Array)):
                continue
            yield container
            if isinstance(container, pikepdf.Array):
                children = list(container)
            else:
                children = [container.get(key) for key in container.keys()]
            pending += [
                child
                for child in children
                if isinstance(child, pikepdf.Object) and not child.is_indirect
            ]


def _is_signature(value):
    return isinstance(value, pikepdf.Dictionary) and (
        "/ByteRange" in value or value.get("/Type") in ("/Sig", "/DocTimeStamp")
    )


def _is_annotation(container):
    return container.get("/Type") == "/Annot" or ("/Subtype" in container and "/Rect" in container)


def _drop_file_annotations(array, found):
    for index in reversed(range(len(array))):
        item = array[index]
        if isinstance(item, pikepdf.Dictionary) and item.get("/Subtype") == "/FileAttachment":
            del array[index]
            found.add("metadata")


# --- Images inside a PDF: their metadata blocks are cut out, without recompressing --------------
# Inline images (inside the page instructions) are not covered: the format limits them to a few KB
# and writers do not put camera files there.


def _clean_image_stream(document, stream):
    filters = stream.get("/Filter")
    if filters is None:
        return False
    filters = list(filters) if isinstance(filters, pikepdf.Array) else [filters]
    cleaner = {"/DCTDecode": _clean_jpeg, "/JPXDecode": _clean_jpeg2000}.get(str(filters[-1]))
    if cleaner is None:
        return False
    parameters = stream.get("/DecodeParms")
    parameters = list(parameters) if isinstance(parameters, pikepdf.Array) else [parameters]
    data = stream.read_raw_bytes()
    if len(filters) > 1:  # for example, Flate over the JPEG: undo only the outer layers
        outer = pikepdf.Stream(document, b"")
        outer.write(data, filter=pikepdf.Array(filters[:-1]))
        data = outer.read_bytes()
    clean = cleaner(data)
    if clean == data:
        return False
    stream.write(clean, filter=filters[-1], decode_parms=parameters[-1])
    return True


def _clean_jpeg(data):
    """Keeps only the segments needed to show the picture (JFIF and Adobe colour among the APPn)."""
    start = data.index(b"\xff\xd8")
    out = bytearray(b"\xff\xd8")
    position = start + 2
    while position < len(data):
        if data[position] != 0xFF:
            raise ValueError("not a JPEG marker")
        while data[position] == 0xFF:  # fill bytes
            position += 1
        marker = data[position]
        position += 1
        if marker == 0xD9:  # end of the picture: whatever comes after it is dropped
            break
        length = int.from_bytes(data[position : position + 2], "big")
        if length < 2:
            raise ValueError("invalid JPEG segment")
        segment = data[position : position + length]
        position += length
        is_metadata = marker == 0xFE or (
            0xE0 <= marker <= 0xEF
            and not (marker == 0xE0 and segment[2:7] == b"JFIF\x00")
            and not (marker == 0xEE and segment[2:7] == b"Adobe")
        )
        if not is_metadata:
            out += bytes((0xFF, marker)) + segment
        if marker == 0xDA:  # compressed data up to the next real marker
            end = position
            while True:
                end = data.find(b"\xff", end)
                if end == -1 or end + 1 >= len(data):
                    end = len(data)
                    break
                if data[end + 1] != 0x00 and not 0xD0 <= data[end + 1] <= 0xD7:
                    break
                end += 2
            out += data[position:end]
            position = end
    return bytes(out + b"\xff\xd9")


def _clean_jpeg2000(data):
    """Drops the XML and UUID boxes, where EXIF, XMP and IPTC live; a bare codestream has none."""
    if data[4:8] != b"jP  ":
        return data
    out = bytearray()
    position = 0
    while position + 8 <= len(data):
        length = int.from_bytes(data[position : position + 4], "big")
        if length == 1:
            length = int.from_bytes(data[position + 8 : position + 16], "big")
        elif length == 0:
            length = len(data) - position
        if length < 8:
            raise ValueError("invalid JPEG 2000 box")
        if data[position + 4 : position + 8] not in (b"xml ", b"uuid", b"uinf"):
            out += data[position : position + length]
        position += length
    return bytes(out)
