"""Keeps personal data and idea contents out of the logs (FR-104, research R14).

Every record goes through `PrivacyFilter` before being written. Text arguments are dropped unless
they look like an internal identifier, and exceptions are reduced to their type and code
locations: their messages may quote values (an IntegrityError shows the duplicated e-mail).
"""

import copy
import logging
import re
import traceback

REMOVED = "[removido]"

_UUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
_SAFE_TEXT = re.compile(
    rf"{_UUID}"
    r"|/[\w\-./]*"  # a path, without query string
    r"|(?:apps|config|celery|django|tests)(?:\.\w+)+"  # code names, such as tasks
    r"|\d+"
)
_REQUEST_LINE = re.compile(
    r"((?:GET|HEAD|POST|PUT|PATCH|DELETE|OPTIONS) [^\s?]+)(?:\?\S*)?( HTTP/\S+)"
)
_EMAIL = re.compile(r"[^\s@<>\"'(),;:]+@[^\s@<>\"'(),;:]+")
# Keys of Celery's own messages; the rest (args, kwargs, exc, return_value...) is dropped.
_CELERY_SAFE_KEYS = {"id", "name", "hostname", "runtime", "description"}


def _clean(value):
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, BaseException):
        return type(value).__name__
    if isinstance(value, type):
        return value.__name__
    text = str(value)
    if _SAFE_TEXT.fullmatch(text):
        return text
    request_line = _REQUEST_LINE.fullmatch(text)
    return "".join(request_line.groups()) if request_line else REMOVED


def safe_traceback(exc):
    """Exception types and code locations, without any message."""
    lines = []
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        lines.append(type(exc).__name__)
        lines += [
            f"  {frame.filename}:{frame.lineno} {frame.name}"
            for frame in traceback.extract_tb(exc.__traceback__)
        ]
        exc = exc.__cause__ or exc.__context__
    return "\n".join(lines)


class PrivacyFilter(logging.Filter):
    """Returns a cleaned copy of the record (the original may be seen by other handlers)."""

    def filter(self, record):
        record = copy.copy(record)
        if isinstance(record.args, dict):
            safe_keys = _CELERY_SAFE_KEYS if record.name.startswith("celery") else ()
            record.args = {
                key: value if key in safe_keys else _clean(value)
                for key, value in record.args.items()
            }
        elif record.args:
            record.args = tuple(_clean(value) for value in record.args)
        try:
            message = record.getMessage()
        except TypeError, ValueError:  # e.g. "%d" whose argument was removed
            message = str(record.msg)
        record.msg, record.args = _EMAIL.sub(REMOVED, message), None
        if record.exc_info and record.exc_info[1]:
            record.exc_text = safe_traceback(record.exc_info[1])
        else:
            record.exc_text = None
        record.exc_info = record.stack_info = None
        return record
