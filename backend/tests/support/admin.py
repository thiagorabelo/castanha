"""Helpers to drive the emergency panel the way a browser does."""

import datetime

from django.contrib.admin.models import LogEntry
from django.forms import MultiWidget


def _as_post(value):
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, datetime.time):
        return value.strftime("%H:%M:%S")
    if hasattr(value, "pk"):
        return str(value.pk)
    return "" if value is None else str(value)


def form_data(response, **changes):
    """The values a browser would send back from a change or add page, with `changes` applied.

    Only the editable fields are sent; a check box that is off is left out, as browsers do.
    """
    form = response.context["adminform"].form
    data = {}
    for name, field in form.fields.items():
        value = changes.get(name, form[name].value())
        if isinstance(field.widget, MultiWidget):
            parts = value if isinstance(value, list) else field.widget.decompress(value)
            for index, part in enumerate(parts):
                data[f"{name}_{index}"] = _as_post(part)
        elif isinstance(value, bool):
            if value:
                data[name] = "on"
        else:
            data[name] = _as_post(value)
    return data


def change(client, obj, **changes):
    url = admin_url(obj, "change")
    return client.post(url, form_data(client.get(url), **changes))


def admin_url(obj_or_model, view, *, app=None):
    opts = obj_or_model._meta
    base = f"/admin/{app or opts.app_label}/{opts.model_name}/"
    if view == "changelist":
        return base
    if view == "add":
        return f"{base}add/"
    return f"{base}{obj_or_model.pk}/{view}/"


def bulk(client, model, action, objects, **extra):
    """Runs a changelist action. `post=yes` is the confirmation of the action's own page."""
    return client.post(
        admin_url(model, "changelist"),
        {"action": action, "_selected_action": [str(o.pk) for o in objects], **extra},
    )


def entries(obj=None):
    queryset = LogEntry.objects.order_by("action_time", "pk")
    if obj is not None:
        queryset = queryset.filter(object_id=str(obj.pk))
    return list(queryset)
