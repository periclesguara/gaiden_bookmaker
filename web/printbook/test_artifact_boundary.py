from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from web.printbook import services


class PrintArtifactBoundaryTests(SimpleTestCase):
    def test_guard_rejects_artifact_outside_its_build_even_with_matching_hash(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.md"
            source.write_text("Approved manuscript")
            outside = root / "other-edition.pdf"
            outside.write_bytes(b"%PDF-1.4")
            edition = SimpleNamespace(
                source_path=str(source), source_sha256=services.sha(source),
                source=SimpleNamespace(status="DONE", qualifies_as_done=True),
            )
            build = SimpleNamespace(
                edition_id=17, version=1, _meta=SimpleNamespace(model_name="interiorbuild"),
                files={"pdf": {"path": str(outside), "sha256": services.sha(outside)}}, snapshot={},
            )
            with (
                patch.object(services.storage, "storage_root", return_value=root),
                patch.object(services, "snapshot", return_value={}),
                patch.object(services, "invalidate") as invalidate,
                patch.object(services.InteriorBuild.objects, "filter", return_value=[build]),
                patch.object(services.CoverBuild.objects, "filter", return_value=[]),
                patch.object(services.PreflightReport.objects, "filter", return_value=[]),
                patch.object(services.PrintExport.objects, "filter", return_value=[]),
            ):
                with self.assertRaisesMessage(ValueError, "builds invalidados"):
                    services.guard(edition)
                invalidate.assert_called_once_with(edition)
                permitted = services.root_for(build) / "INTERIOR.pdf"
                permitted.parent.mkdir(parents=True)
                outside.rename(permitted)
                build.files["pdf"]["path"] = str(permitted)
                invalidate.reset_mock()
                self.assertEqual(services.guard(edition), source)
                invalidate.assert_not_called()
