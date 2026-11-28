import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from bs4 import BeautifulSoup
from django.test import SimpleTestCase

from editorial.edition_renderer import EditionRenderer, RenderUnit, THEME_ROOT


class EpubReadingLayoutTests(SimpleTestCase):
    def test_separate_illustration_page_has_no_title_or_prose(self):
        renderer = object.__new__(EditionRenderer)
        renderer.theme = json.loads((THEME_ROOT / "theme.json").read_text())
        self.assertTrue(renderer.theme["illustration_opening_separate_xhtml"])
        renderer.edition = SimpleNamespace(language=SimpleNamespace(code="en"))
        renderer._metadata = {}
        unit = RenderUnit(
            "chapter", "chapter-001", "Chapter 01", "Chapter 01", "chapter_001.xhtml",
            '<figure><img src="../images/01.jpg" alt="Scene"/></figure>'
            '<p>First paragraph.</p><p>Last paragraph.</p>',
        )
        with TemporaryDirectory() as directory:
            renderer._render_units(Path(directory), [unit])
            opening = BeautifulSoup((Path(directory) / unit.opening_filename).read_text(), "xml")
            text = BeautifulSoup((Path(directory) / unit.filename).read_text(), "xml")
        self.assertIsNotNone(opening.find("img"))
        self.assertIsNone(opening.find("h1"))
        self.assertEqual(opening.find("body").get_text(strip=True), "")
        self.assertIsNone(text.find("img"))
        self.assertEqual(text.find("h1").get_text(), "Chapter 01")
        self.assertEqual([p.get_text() for p in text.select('.chapter-body p')], ["First paragraph.", "Last paragraph."])

    def test_obsolete_edition_override_cannot_disable_canonical_layout(self):
        from unittest.mock import patch
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'edition_theme.json').write_text(json.dumps({
                'illustration_opening_separate_xhtml': False,
            }))
            edition = SimpleNamespace(work=SimpleNamespace(code='test'), language=SimpleNamespace(code='en'))
            with patch('editorial.edition_renderer.storage.builds_dir', return_value=root):
                renderer = EditionRenderer(edition)
            self.assertTrue(renderer.theme['illustration_opening_separate_xhtml'])

    def test_inline_illustration_stays_with_prose_without_empty_opening(self):
        renderer = object.__new__(EditionRenderer)
        renderer.theme = json.loads((THEME_ROOT / 'theme.json').read_text())
        renderer.edition = SimpleNamespace(language=SimpleNamespace(code='en'))
        renderer._metadata = {}
        unit = RenderUnit('chapter', 'chapter-001', 'Chapter 01', 'Chapter 01', 'chapter_001.xhtml',
                          '<p>Before image.</p><figure><img src="../images/01.jpg"/></figure><p>After image.</p>')
        with TemporaryDirectory() as directory:
            renderer._render_units(Path(directory), [unit])
            self.assertEqual(len(list(Path(directory).glob('*.xhtml'))), 1)
            soup = BeautifulSoup((Path(directory) / unit.filename).read_text(), 'xml')
        self.assertEqual(unit.opening_filename, '')
        self.assertEqual([p.get_text() for p in soup.select('.chapter-body p')], ['Before image.', 'After image.'])
        self.assertIsNotNone(soup.select_one('.chapter-body img'))
