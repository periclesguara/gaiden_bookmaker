"""Preserve the existing historical suite without exposing legacy production routes."""
from django.shortcuts import render
from django.urls import include, path

from editorial.models import Edition
from gaiden.application.dashboard.home import home_projection
from gaiden.application.builds.finalized_projects import finalized_project_builds
from web.writer.models import Manuscript
from .urls import urlpatterns as active_patterns


def historical_home(request):
    context = home_projection()
    cards = context["cards"]
    finalized_edition_ids = {build.edition_id for build in finalized_project_builds()}
    cards.extend([
        {
            "key": "manual", "title": "Bookmaker — Manual / AI",
            "description": "Historical regression profile.",
            "count": max(Edition.objects.count() - len(finalized_edition_ids), 0),
            "status": "Editions available for production",
            "route": "manual_ai:home", "action": "Open Bookmaker",
        },
        {
            "key": "writer", "title": "Writer",
            "description": "Historical regression profile.",
            "count": Manuscript.objects.count(), "status": "Manuscripts",
            "route": "writer:home", "action": "Open Writer",
        },
    ])
    context["total_modules"] = len(cards)
    return render(request, "gaiden_portal/home.html", context)


urlpatterns = [
    path("", historical_home, name="root"),
    path("writer/", include("web.writer.urls")),
    path("manual/", include("web.manual_ai.urls")),
    *[pattern for pattern in active_patterns if getattr(pattern, "name", None) != "root"],
]
