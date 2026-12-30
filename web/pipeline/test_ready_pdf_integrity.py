import hashlib
import json
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from pipeline.services import ready_manuscript


class ReadyPdfIntegrityTests(TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        self.edition = SimpleNamespace(pk=17)
        stack.enter_context(patch.object(ready_manuscript.paths, "edition_build_dir", return_value=self.root))
        stack.enter_context(patch.object(ready_manuscript, "verify_body"))
        self.renderer = stack.enter_context(patch.object(ready_manuscript, "EditionRenderer")).return_value
        self.renderer.preview_is_approved.return_value = True
        self.renderer.verify_render.return_value = {"fingerprint": "approved-preview", "spine": []}
        self.renderer.preview_root = self.root
        self.pdf = self.root / "BOOK.INTAKE.PDF"
        self.pdf.write_bytes(b"%PDF-1.4\napproved")
        self.receipt = self.root / "intake-reading-pdf.json"
        self.receipt.write_text(json.dumps({
            "edition_id": 17,
            "fingerprint": "approved-preview",
            "sha256": hashlib.sha256(self.pdf.read_bytes()).hexdigest(),
        }))
        (self.root / "intake-ready-manuscript.json").write_text("{}")

    def test_current_pdf_is_available(self):
        self.assertEqual(ready_manuscript.verified_pdf_path(self.edition), self.pdf)

    def test_changed_or_unapproved_preview_blocks_old_pdf(self):
        self.renderer.preview_is_approved.return_value = False
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))
        self.renderer.preview_is_approved.return_value = True
        self.renderer.verify_render.return_value = {"fingerprint": "new-approved-preview"}
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))

    def test_changed_pdf_or_missing_receipt_is_rejected(self):
        self.pdf.write_bytes(b"%PDF-1.4\nchanged")
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))
        self.receipt.unlink()
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))

    def test_wrong_edition_and_malformed_receipt_are_rejected(self):
        self.edition.pk = 18
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))
        self.receipt.write_text("[]")
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))

    def test_changed_body_blocks_pdf(self):
        ready_manuscript.verify_body.side_effect = ValueError("Changed body")
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))

    def test_symlink_pdf_is_rejected(self):
        original = self.pdf.rename(self.root / "original.pdf")
        self.pdf.symlink_to(original)
        self.assertIsNone(ready_manuscript.verified_pdf_path(self.edition))

    def test_failed_export_preserves_previous_pdf_and_receipt(self):
        previous = self.pdf.read_bytes(), self.receipt.read_bytes()
        with patch.object(ready_manuscript.subprocess, "run", return_value=SimpleNamespace(returncode=1, stderr="render failed")):
            with self.assertRaises(ValueError):
                ready_manuscript.export_pdf(self.edition)
        self.assertEqual((self.pdf.read_bytes(), self.receipt.read_bytes()), previous)

    def test_pdf_export_records_the_render_and_file_digest(self):
        def render(command, **kwargs):
            Path(command[command.index("--output") + 1]).write_bytes(b"%PDF-1.4\nnew")
            return SimpleNamespace(returncode=0)

        with patch.object(ready_manuscript.subprocess, "run", side_effect=render):
            ready_manuscript.export_pdf(self.edition)
        self.assertEqual(ready_manuscript.verified_pdf_path(self.edition), self.pdf)
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual(receipt["sha256"], hashlib.sha256(self.pdf.read_bytes()).hexdigest())

    def test_download_rejects_pdf_from_an_old_preview(self):
        from django.http import Http404
        from django.test import RequestFactory
        from pipeline import views

        self.renderer.preview_is_approved.return_value = False
        with patch.object(views, "get_object_or_404", return_value=self.edition):
            with self.assertRaises(Http404):
                views.download_intake_pdf(RequestFactory().get("/reading-pdf/"), self.edition.pk)

    def test_download_streams_verified_pdf(self):
        from django.test import RequestFactory
        from pipeline import views

        with patch.object(views, "get_object_or_404", return_value=self.edition):
            response = views.download_intake_pdf(RequestFactory().get("/reading-pdf/"), self.edition.pk)
            try:
                self.assertEqual(b"".join(response.streaming_content), self.pdf.read_bytes())
            finally:
                response.close()
