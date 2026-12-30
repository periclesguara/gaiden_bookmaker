from collections_module.models import Collection
from gaiden.application.builds.finalized_projects import finalized_project_builds
from pipeline.models import IntakeItem
from web.printbook.models import PrintEdition


def home_projection() -> dict:
    finalized = finalized_project_builds()
    cards = [
        {
            "key": "printbook", "title": "04 · PrintBook",
            "description": "Configure edições físicas, componha o miolo e confira os bloqueios técnicos de impressão.",
            "count": PrintEdition.objects.count(), "status": "Edições físicas",
            "route": "printbook:home", "action": "Abrir PrintBook",
        },
        {
            "key": "intake",
            "title": "Intake",
            "description": "Import sources, manage Drive and prepare deterministic official bodies.",
            "count": IntakeItem.objects.filter(status="REGISTERED").count(),
            "status": "Registered sources",
            "route": "intake:home",
            "action": "Open Intake",
        },
        {
            "key": "collections",
            "title": "Collections",
            "description": "Assemble collections from identified, approved editorial editions.",
            "count": Collection.objects.count(),
            "status": "Collection projects",
            "route": "collection_new",
            "action": "Open Collections",
        },
        {
            "key": "finalized",
            "title": "Projetos Finalizados",
            "description": "Review valid final editions, validation evidence, history and downloads.",
            "count": len(finalized),
            "status": "Validated final builds",
            "route": "finalized_projects:list",
            "action": "View Finalized Projects",
        },
    ]
    return {"cards": cards, "total_modules": len(cards)}
