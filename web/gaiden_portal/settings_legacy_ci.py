"""Historical regression suite only; never use for operator deployment."""
from .settings_ci import *  # noqa: F403,F401

INSTALLED_APPS = [*INSTALLED_APPS, "web.writer.apps.WriterConfig", "web.manual_ai.apps.ManualAIConfig"]  # noqa: F405
ROOT_URLCONF = "gaiden_portal.urls_legacy_ci"
