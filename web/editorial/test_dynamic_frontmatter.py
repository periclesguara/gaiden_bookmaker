from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from gaiden.frontmatter_templates import RIGHTS, TITLE, normalize, render_pages
from pipeline.models import BookEditionTemplate
from .frontmatter import build_frontmatter_files, edition_pages, template_for
from .models import Contributor, Edition, Language, Seal, Work


class PageTests(SimpleTestCase):
    def test_localization_and_territory(self):
        for lang, credit, territory in (
            ("en", "Edited and adapted by", "in the United States"),
            ("es", "Edición y adaptación de", "en los Estados Unidos"),
            ("pt", "Edição e adaptação de", "nos Estados Unidos"),
            ("pt-BR", "Edição e adaptação de", "nos Estados Unidos"),
            ("ptbr", "Edição e adaptação de", "nos Estados Unidos"),
        ):
            with self.subTest(lang=lang):
                pages = render_pages(lang, dict(title="A & B", editor="ABC", adapter="ABC",
                                     country="Portugal", public_domain_country="US",
                                     year=2029, original_year=1802, copyright_holder="Holder"))
                self.assertIn(credit, pages["title_page"])
                self.assertEqual(pages["title_page"].count("ABC"), 1)
                for term in (territory, "Portugal", "1802", "© 2029 Holder"):
                    self.assertIn(term, pages["rights_page"])

    def test_no_inferred_roles_or_rights(self):
        template = BookEditionTemplate(language="en", title="New", collaborator_name="Someone",
                                       publication_year=2030, country_name="Spain")
        preview = template.preview_pages()
        for word in ("Doyle", "MantaQuest", "RinoBooks", "Someone", "adapted",
                     "public domain", "All rights reserved", "{", "None"):
            self.assertNotIn(word, str(list(preview.values())))
        self.assertIn("© 2030", preview["copyright"])

    def test_distinct_credits_and_custom_text(self):
        t = BookEditionTemplate(language="es", title="Libro", editor_name="A", adapter_name="B",
                                copyright_text="Aviso de {editor} para {title}")
        self.assertIn("Edición de  \nA", t.frontispiece_rendered)
        self.assertIn("Adaptación de  \nB", t.frontispiece_rendered)
        self.assertEqual(t.copyright_rendered, "Aviso de A para Libro")
        self.assertEqual(t.copyright_text, "Aviso de {editor} para {title}")

    def test_exact_old_default_only(self):
        old = "{title}\nby {author}\n\nModern {language} Edition\nadapted by {adapter}\n\n{imprint}\n{city}, {country} · {year}"
        t = BookEditionTemplate(language="en", frontispiece_text=old)
        t.apply_language_defaults_if_empty()
        self.assertEqual(t.frontispiece_text, TITLE)
        t.frontispiece_text = old + " (custom)"
        t.apply_language_defaults_if_empty()
        self.assertEqual(t.frontispiece_text, old + " (custom)")


class FormTests(TestCase):
    def setUp(self):
        lang = Language.objects.create(code="pt-br", name="Portuguese", native_name="Português")
        work = Work.objects.create(code="demo", title="Original", year=1880,
                                   author=Contributor.objects.create(name="Author"), original_language=lang)
        self.edition = Edition.objects.create(work=work, language=lang, title="Obra",
                                              seal=Seal.objects.create(name="Selo", slug="selo"))
        self.url = reverse("frontmatter_template_edit", args=["demo", "ptbr"])

    def test_preview_save_export(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        t = BookEditionTemplate.objects.get()
        self.assertEqual(t.original_year, 1880)
        self.assertEqual(t.language, normalize(self.edition.language.code))
        self.assertNotIn("domínio público", t.copyright_rendered)
        data = dict(title="Nova obra", author_name="Author", publication_year="2031",
                    seal_name="Marca", editor_name="Ed", adapter_name="Ad", city_name="Porto",
                    country_name="Portugal", original_title="Original", original_year="1880",
                    source_url="https://example.org/book", source_name="Acervo",
                    public_domain_country="BR", edition_copyright_holder="Titular",
                    frontispiece_text=TITLE, copyright_text=RIGHTS, confirm_overwrite="1")
        preview = self.client.post(self.url, {**data, "_preview": "1"}).json()
        t.refresh_from_db()
        self.assertEqual(t.title, "Obra")
        with TemporaryDirectory() as tmp, patch("editorial.views.PROJECT_ROOT", Path(tmp)):
            saved = self.client.post(self.url, data)
            self.assertEqual(saved.status_code, 302, getattr(saved, "context", None) and saved.context["form"].errors)
            self.edition.refresh_from_db()
            self.assertEqual(preview, edition_pages(self.edition))
            folder = Path(tmp) / "data" / "frontmatter" / "demo" / "pt-br"
            for key, page in preview.items():
                markdown = (folder / (key + ".md")).read_text(encoding="utf-8")
                for line in page.splitlines():
                    self.assertIn(line, markdown)
                self.assertEqual(markdown.count("Nova obra"), 1)
            for token in ("no Brasil", "Porto, Portugal", "Acervo", "https://example.org/book",
                          "2031 Titular", "Marca", "1880"):
                self.assertIn(token, preview["copyright"])
            self.edition.title = "Atualizada"
            build_frontmatter_files(self.edition, Path(tmp) / "data" / "frontmatter")
            self.assertIn("Atualizada", (folder / "frontispiece.md").read_text(encoding="utf-8"))

    def test_no_reset_on_language_navigation(self):
        t = template_for(self.edition, "pt-br")
        t.copyright_text = "Licença própria"
        t.save()
        self.client.get(self.url + "?apply_defaults=1")
        t.refresh_from_db()
        self.assertEqual(t.copyright_text, "Licença própria")
        self.assertEqual(BookEditionTemplate.objects.count(), 1)

    def test_preview_only_does_not_create_template(self):
        self.client.post(self.url, {"_preview": "1", "title": "Draft"})
        self.assertFalse(BookEditionTemplate.objects.exists())

    def test_build_without_optional_about_or_stale_files(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "text.md"
            source.write_text("Manuscript", encoding="utf-8")
            target = Path(tmp) / "merged.md"
            with patch("pipeline.services.paths.miolo_md_path_for_language", return_value=source):
                call_command("build_book_text", book_code="demo", language="pt-br", output=str(target))
            merged = target.read_text(encoding="utf-8")
            self.assertIn("Direitos autorais", merged)
            self.assertIn("Manuscript", merged)
            self.assertIn("1880", merged)

    def test_automatic_epub_does_not_request_an_extra_title(self):
        from .kdp_mode import build_epub_for_edition

        with TemporaryDirectory() as tmp, patch("editorial.kdp_mode.builds_dir", return_value=Path(tmp)):
            (Path(tmp) / "kdp_merged.md").write_text("# Test", encoding="utf-8")
            with patch("editorial.kdp_mode.subprocess.run") as run:
                run.return_value.returncode = 0
                build_epub_for_edition(self.edition)
                self.assertIn("--epub-title-page=false", run.call_args.args[0])
