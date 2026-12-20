"""Full-text search of the catalog (research R1)."""

import re

from django.contrib.postgres.search import SearchQuery
from django.db.models import Func, Q, TextField, Value

# Accented and plain letters alike, so that "Góes" and "goes" are still the same word.
_PLURAL = r"[oóôõOÓÔÕ][eE][sS]\M"


def fold_plural(expression):
    """Turns a final "-ões" into "-ao" ("inovações" -> "inovaçao").

    Without accents the stemmer does not relate the two endings. Use it on both sides, the indexed
    text and the query, always before the `pt_unaccent` configuration.
    """
    return Func(
        expression,
        Value(_PLURAL),
        Value("ao"),
        Value("g"),
        function="regexp_replace",  # immutable, as a generated column requires
        output_field=TextField(),
    )


MAX_QUERY_LENGTH = 200
_WORD = re.compile(r"\w+", re.UNICODE)


def search_terms(text):
    """The words of what the person typed, with everything that `tsquery` reads as syntax gone.

    Letters and digits only, so `&`, `|`, `!`, `:`, `<->`, quotes and parentheses never become
    operators, and the text is never SQL either: it only reaches the database as a parameter.
    """
    return _WORD.findall(text.replace("\x00", " "))


def _fold_plural(word):
    """`fold_plural` for a word typed by the person, with the same pattern."""
    return re.sub(_PLURAL.replace(r"\M", r"\b"), "ao", word)


def search_filter(text):
    """A filter on `Idea.search_vector`, or None when the text has no words (no search at all).

    Every word is a prefix and all must be present (AND). A text with only words that the
    dictionary discards, such as "de", matches nothing instead of everything.
    """
    terms = search_terms(text)
    if not terms:
        return None
    query = None
    for term in terms:
        # "raw" hands the text to `to_tsquery('pt_unaccent', ...)` as one parameter.
        part = SearchQuery(f"{_fold_plural(term)}:*", config="pt_unaccent", search_type="raw")
        query = part if query is None else query & part
    return Q(search_vector=query)
