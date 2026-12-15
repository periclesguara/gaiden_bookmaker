import os
import shutil
import subprocess
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import skipUnless
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from editorial.edition_renderer import EditionRenderer
from editorial.models import Contributor, Edition, EditionBuild, Language, Seal, Work

from .models import BookEditionTemplate, ManualTranslationJob
from .services import paths, ready_manuscript


class ReadyManuscriptTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        pt, _ = Language.objects.get_or_create(code="ptbr", defaults={"name": "Portuguese", "native_name": "Português"})
        en, _ = Language.objects.get_or_create(code="en", defaults={"name": "English", "native_name": "English"})
        seal = Seal.objects.create(name="Example Press", slug="intake-test-press")
        author = Contributor.objects.create(name="Example Author")
        work = Work.objects.create(code="book_0915", title="Example Book", author=author, original_language=pt)
        cls.pt = Edition.objects.create(work=work, language=pt, seal=seal, title="Exemplo")
        cls.en = Edition.objects.create(work=work, language=en, seal=seal, title="Example")

    def setUp(self):
        storage_dir = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"GAIDEN_STORAGE_ROOT": storage_dir}))
        self.body = "# Capítulo 1\r\n\r\nEste é o texto definitivo.\r\n".encode()
        self.source = Path(storage_dir) / "originals" / self.pt.work.code / "ptbr" / "exemplo.md"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(self.body)
        self.pt.raw_source_path = str(self.source)
        self.pt.save(update_fields=["raw_source_path"])
        self.production = reverse("post_intake_workflow", args=[self.pt.pk])
        self.confirm = reverse("confirm_intake_manuscript", args=[self.pt.pk])

    def test_reuses_the_imported_edition_without_a_translation_job(self):
        initial = self.client.get(self.production)
        self.assertContains(initial, "Confirmar manuscrito pronto")
        self.assertEqual(self.client.get(self.confirm).status_code, 405)
        self.assertFalse(paths.final_md_path(self.pt).exists())
        self.assertRedirects(self.client.post(self.confirm), self.production)
        page = self.client.get(self.production, {"target": "en_us"})
        self.assertContains(page, "Miolo confirmado")
        self.assertContains(page, "Editar front matter")
        self.assertContains(page, "Salvar capa")
        self.assertContains(page, "Salvar imagens")
        self.assertContains(page, "Gerar EPUB")
        self.assertContains(page, "Gerar PDF")
        self.assertNotContains(page, "Google Drive Translate")
        self.assertNotContains(page, "Aprovar MD final")
        self.assertEqual(page.context["target_edition"], self.pt)
        self.assertFalse(paths.final_md_path(self.en).exists())
        self.assertFalse(ManualTranslationJob.objects.exists())
        self.assertEqual(paths.final_md_path(self.pt).read_bytes(), self.body)
        self.assertEqual(self.source.read_bytes(), self.body)
        self.assertRedirects(self.client.post(self.confirm), self.production)
        ready_manuscript.verify_body(self.pt)

    def test_conflict_and_changed_approved_body_fail_closed(self):
        final = paths.final_md_path(self.pt)
        final.parent.mkdir(parents=True)
        final.write_bytes(b"Different body")
        result = self.client.post(self.confirm, follow=True)
        self.assertContains(result, "Já existe um artefato diferente")
        self.assertEqual(final.read_bytes(), b"Different body")
        self.assertFalse(ready_manuscript.is_adopted(self.pt))

        final.write_bytes(self.body)
        self.client.post(self.confirm)
        final.write_bytes(b"Edited elsewhere")
        result = self.client.post(reverse("premium_epub_approve", args=[self.pt.pk]), follow=True)
        self.assertContains(result, "O miolo confirmado no Intake está ausente ou foi alterado")

    def test_rejects_other_source_types_and_invalid_utf8(self):
        self.source.write_bytes(b"broken\xff")
        result = self.client.post(self.confirm, follow=True)
        self.assertContains(result, "Salve o manuscrito em UTF-8")
        self.assertFalse(ready_manuscript.is_adopted(self.pt))
        outside = Path(self.enterContext(TemporaryDirectory())) / "other.md"
        outside.touch()
        self.assertIsNone(ready_manuscript.imported_text_path(str(outside)))

    def _prepare_approved_edition(self):
        self.client.post(self.confirm)
        template = BookEditionTemplate.objects.get(book_code=self.pt.work.code, language="ptbr")
        template.frontispiece_text = "Frontispício do teste"
        template.copyright_text = "Copyright do teste"
        template.about_edition_text = "Sobre a edição de teste"
        template.save(update_fields=["frontispiece_text", "copyright_text", "about_edition_text"])
        cover = self.source.parent / "cover.jpg"
        Image.new("RGB", (200, 300), color="blue").save(cover)
        self.pt.cover_filepath = str(cover)
        self.pt.save(update_fields=["cover_filepath"])
        figure = self.source.parent / "01.jpg"
        Image.new("RGB", (120, 80), color="green").save(figure)
        upload = self.client.post(
            reverse("edition_steps", args=[self.pt.pk]),
            {
                "action": "upload_gallery_files",
                "return_to": "post_intake",
                "confirm_generated_images": "1",
                "images_files": SimpleUploadedFile("01.jpg", figure.read_bytes(), content_type="image/jpeg"),
            },
            follow=True,
        )
        self.assertContains(upload, "1 imagem salva")
        approval = self.client.post(reverse("premium_epub_approve", args=[self.pt.pk]), follow=True)
        self.assertContains(approval, "PREVIEW_APPROVED")
        self.assertTrue(EditionRenderer(self.pt).preview_is_approved())

    @skipUnless(shutil.which("epubcheck") and shutil.which("pandoc"), "EPUBCheck and Pandoc required")
    def test_approved_epub_is_packaged_checked_and_downloadable(self):
        self._prepare_approved_edition()
        export = reverse("pipeline_run_edition_step", args=[self.pt.pk, "export_epub"])
        response = self.client.post(export, {"return_to": "post_intake"}, follow=True)
        self.assertTrue(response.context["epub_download_url"], " ".join(str(message) for message in response.context["messages"]))
        build = EditionBuild.objects.get(edition=self.pt, is_final=True)
        self.assertTrue(build.qualifies_as_done)
        epub = self.client.get(reverse("final_build_download", args=[build.pk]))
        self.assertEqual(epub.status_code, 200)
        with ZipFile(BytesIO(b"".join(epub.streaming_content))) as archive:
            chapter = archive.read("EPUB/text/chapter_001.xhtml").decode()
            self.assertIn("Este é o texto definitivo.", chapter)

    @skipUnless(all(shutil.which(x) for x in ("pandoc", "lualatex", "pdftotext", "pdfimages")), "PDF tools required")
    def test_reading_pdf_includes_manuscript_cover_and_figure(self):
        self._prepare_approved_edition()
        export = reverse("pipeline_run_edition_step", args=[self.pt.pk, "export_pdf"])
        response = self.client.post(export, {"return_to": "post_intake"}, follow=True)
        self.assertIn("PDF OK", " ".join(str(message) for message in response.context["messages"]))
        pdf = self.client.get(reverse("download_intake_pdf", args=[self.pt.pk]))
        self.assertEqual(pdf.status_code, 200)
        contents = b"".join(pdf.streaming_content)
        self.assertTrue(contents.startswith(b"%PDF-"))
        text = subprocess.check_output(["pdftotext", "-", "-"], input=contents).decode()
        self.assertIn("Este é o texto definitivo.", text)
        self.assertIn("Frontispício do teste", text)
        images = subprocess.check_output(["pdfimages", "-list", "-"], input=contents).decode()
        self.assertGreaterEqual(sum(" image " in line for line in images.splitlines()), 2)
