"""Access to the private bucket. Its addresses never reach the browser (research R5)."""

from botocore.exceptions import ClientError
from django.core.files.storage import default_storage

PREFIX = "attachments/"
CHUNK_BYTES = 256 * 1024


def save(key, file):
    default_storage.save(key, file)


def read(key):
    with default_storage.open(key) as file:
        return file.read()


def delete(key):
    default_storage.delete(key)


def stream(key, start, end):
    """Chunks of the object from byte `start` to `end`, inclusive; None if it does not exist."""
    try:
        answer = default_storage.bucket.Object(key).get(Range=f"bytes={start}-{end}")
    except ClientError as exc:
        if exc.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return None
        raise
    return answer["Body"].iter_chunks(CHUNK_BYTES)


def keys_older_than(moment):
    for item in default_storage.bucket.objects.filter(Prefix=PREFIX):
        if item.last_modified < moment:
            yield item.key
