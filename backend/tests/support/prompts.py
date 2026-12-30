"""The prompt created by the migration, which is the only place where it is written."""

from importlib import import_module


def initial_text():
    return import_module("apps.ai_evaluation.migrations.0003_prompt_version").INITIAL_TEXT
