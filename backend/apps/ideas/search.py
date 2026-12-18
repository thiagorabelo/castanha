"""Full-text search of the catalog (research R1)."""

from django.db.models import Func, TextField, Value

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
