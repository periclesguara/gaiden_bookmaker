"""Active deployment must work with frozen modules physically unavailable."""
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


class ActiveIsolationTests(SimpleTestCase):
    def test_active_startup_and_routes_without_frozen_modules(self):
        repo = Path(__file__).resolve().parents[2]
        script = """
import importlib.abc
import sys
from unittest.mock import patch
import django

blocked = ("web.writer", "writer", "gaiden.writer_engine", "web.manual_ai", "manual_ai")
class BlockFrozen(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == name or fullname.startswith(name + ".") for name in blocked):
            raise AssertionError("Forbidden active import: " + fullname)
sys.meta_path.insert(0, BlockFrozen())
django.setup()
from django.apps import apps
from django.core.checks import run_checks
from django.urls import reverse, NoReverseMatch
from django.test import RequestFactory
from django.template.loader import render_to_string
from gaiden.application.dashboard.home import home_projection
from web.intake import views as intake_views
from web.printbook import views as printbook_views
assert not apps.is_installed("web.writer")
assert not apps.is_installed("web.manual_ai")
assert not [error for error in run_checks() if error.is_serious()]
for route in ("root", "intake:home", "printbook:home", "post_intake_workflow", "chapter_translation_split"):
    args = [1] if route in ("post_intake_workflow", "chapter_translation_split") else []
    assert reverse(route, args=args)
for route in ("writer:home", "manual_ai:home"):
    try:
        reverse(route)
    except NoReverseMatch:
        pass
    else:
        raise AssertionError("Frozen route exposed: " + route)
with patch("gaiden.application.dashboard.home.finalized_project_builds", return_value=[]), \\
     patch("gaiden.application.dashboard.home.PrintEdition.objects.count", return_value=0), \\
     patch("gaiden.application.dashboard.home.IntakeItem.objects.filter") as items, \\
     patch("gaiden.application.dashboard.home.Collection.objects.count", return_value=0):
    items.return_value.count.return_value = 0
    projection = home_projection()
assert {card["key"] for card in projection["cards"]} == {"intake", "printbook", "collections", "finalized"}
assert "Open Writer" not in render_to_string("gaiden_portal/home.html", projection)
with patch("web.intake.views.imported_titles", return_value=[]):
    response = intake_views.home(RequestFactory().get("/intake/"))
    assert response.status_code == 200 and b"/writer/" not in response.content
with patch("web.printbook.views.catalog.catalog", return_value=[]), \
     patch("web.printbook.views.PrintEdition.objects.filter") as print_editions:
    print_editions.return_value.order_by.return_value = []
    response = printbook_views.home(RequestFactory().get("/printbook/"))
    assert response.status_code == 200 and b"/writer/" not in response.content
assert not any(module == name or module.startswith(name + ".") for module in sys.modules for name in blocked)
"""
        env = dict(os.environ, DJANGO_SETTINGS_MODULE="gaiden_portal.settings")
        env["PYTHONPATH"] = os.pathsep.join((str(repo), str(repo / "web")))
        result = subprocess.run(
            [sys.executable, "-c", script], cwd=repo, env=env,
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
