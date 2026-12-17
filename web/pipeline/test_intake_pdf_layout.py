import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import skipUnless

from django.test import SimpleTestCase
from PIL import Image

from pipeline.services.intake_pdf_layout import build_pdf


@skipUnless(all(shutil.which(x) for x in ('pandoc', 'lualatex', 'pdftotext', 'pdfimages')), 'PDF tools required')
class IntakePdfLayoutTests(SimpleTestCase):
    def test_reference_order_separate_openings_no_blank_pages_and_isolated_end(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / 'EPUB'
            text = package / 'text'
            text.mkdir(parents=True)
            Image.new('RGB', (600, 900), 'navy').save(text / 'cover.jpg')
            Image.new('RGB', (600, 400), 'green').save(text / 'figure.jpg')
            pages = {
                'cover.xhtml': '<img src="cover.jpg">',
                'title_page.xhtml': '<section epub:type="titlepage"><p>Livro de teste</p></section>',
                'copyright.xhtml': '<h1>Direitos autorais</h1><p>Créditos preservados.</p>',
                'chapter_001_opening.xhtml': '<h1>Primeiro capítulo</h1><figure><img src="figure.jpg"></figure>',
                'chapter_001.xhtml': '<p>Texto do primeiro capítulo.</p>',
                'chapter_002_opening.xhtml': '<h1>Segundo capítulo</h1><figure><img src="figure.jpg"></figure>',
                'chapter_002.xhtml': '<p>Texto do segundo capítulo.</p>',
                'the_end.xhtml': '<h1>Fim</h1>',
            }
            for name, body in pages.items():
                (text / name).write_text(f'<html><head><title>Fim</title></head><body>{body}</body></html>')
            output = root / 'test.pdf'
            build_pdf(package, ['text/' + name for name in pages], output, language='ptbr')
            extracted = subprocess.check_output(['pdftotext', '-layout', str(output), '-']).decode()
            physical = extracted.split('\f')
            self.assertFalse(physical[0].strip())  # Cover, no synthetic title or folio.
            self.assertTrue(all(p.strip() for p in physical[1:-1]))
            self.assertIn('Livro de teste', physical[1])
            self.assertLess(extracted.index('Livro de teste'), extracted.index('Direitos autorais'))
            for title in ('Primeiro capítulo', 'Segundo capítulo'):
                index = next(i for i, value in enumerate(physical) if title in value)
                self.assertNotIn('Texto do', physical[index])
                self.assertIn('Texto do', physical[index + 1])
            self.assertEqual([p.split() for p in physical if 'Fim' in p], [['Fim', '8']])
            self.assertEqual(physical[-2].split(), ['Fim', '8'])
            self.assertNotIn('Figure', extracted)
            images = subprocess.check_output(['pdfimages', '-list', str(output)]).decode()
            self.assertEqual(sum(' image ' in line for line in images.splitlines()), 3)

    def test_free_edition_has_distribution_marks(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            text = root / 'EPUB' / 'text'
            text.mkdir(parents=True)
            (text / 'copyright.xhtml').write_text('<html><body>RinoBooks · Edição digital gratuita</body></html>')
            (text / 'the_end.xhtml').write_text('<html><body>Fim</body></html>')
            output = root / 'free.pdf'
            build_pdf(text.parent, ['text/copyright.xhtml', 'text/the_end.xhtml'], output, language='ptbr')
            extracted = subprocess.check_output(['pdftotext', str(output), '-']).decode()
            self.assertIn('Venda proibida', extracted)
            self.assertIn('rinobooks.com', extracted)
