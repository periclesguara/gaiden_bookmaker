"""Boundary and component regression coverage for the local cover-v2 integration."""
import json
import os
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch

from django.test import RequestFactory, SimpleTestCase, TestCase
from editorial.models import EditionBuild
from web.printbook import tests as fixtures
from web.printbook.forms import CoverDesignForm
from web.printbook import services
from web.printbook.views import _cover_stage_post_data, _cover_stage_files, _cover_stage_form, cover_dashboard
from web.printbook import test_preview


class ComponentIsolationTests(SimpleTestCase):
    def test_legacy_saved_fonts_do_not_block_an_independent_front_save(self):
        saved = {'cover_font_family': 'TeX Gyre Pagella',
                 'spine_font_family': 'TeX Gyre Pagella',
                 'back_element_body_font_family': 'TeX Gyre Termes'}
        data = test_preview.CoverStudioFormTests()._data()
        data.update(current_stage='front', front_title_font_family='EB Garamond')
        form = _cover_stage_form(RequestFactory().post('/', data), SimpleNamespace(cover_settings=saved))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['cover_font_family'], saved['cover_font_family'])
        self.assertEqual(form.cleaned_data['back_element_body_font_family'], saved['back_element_body_font_family'])
        self.assertEqual(form.cleaned_data['spine_font_family'], 'EB Garamond')

    def test_each_component_preserves_other_saved_text_and_art(self):
        saved = {'title': 'Saved front', 'back_text': 'Saved back', 'spine_title': 'Saved spine',
                 'front_title_font_family': 'EB Garamond'}
        for stage, owned in [('front', 'title'), ('back', 'back_text'), ('spine', 'spine_title')]:
            with self.subTest(stage=stage):
                data = test_preview.CoverStudioFormTests()._data()
                data.update({k: 'Unsaved other panel' for k in ('title', 'back_text', 'spine_title')})
                data.update(current_stage=stage, continue_to=stage)
                request = RequestFactory().post('/', data)
                merged = _cover_stage_post_data(request, SimpleNamespace(cover_settings=saved))
                form = CoverDesignForm(merged)
                self.assertTrue(form.is_valid(), form.errors)
                for key in ('title', 'back_text', 'spine_title'):
                    self.assertEqual(form.cleaned_data[key], 'Unsaved other panel' if key == owned else saved[key])
                self.assertEqual(form.cleaned_data['spine_font_family'], form.cleaned_data['front_title_font_family'])
                from django.core.files.uploadedfile import SimpleUploadedFile
                upload_data = dict(data)
                for name in ('cover_image', 'back_image', 'spine_image', 'template'):
                    upload_data[name] = SimpleUploadedFile(name+'.png', b'disposable')
                request = RequestFactory().post('/', upload_data)
                self.assertEqual(set(_cover_stage_files(request)), {dict(front='cover_image', back='back_image', spine='spine_image')[stage]})


class CoverBoundaryTests(TestCase):
    setUp = fixtures.PrintBuildStateTests.setUp
    _interior = fixtures.PrintBuildStateTests._interior
    _proof_pdf = staticmethod(fixtures.PrintBuildStateTests._proof_pdf)

    def check_boundary(self, pages):
        for provider, threshold, trim in [('ingramspark', 50, '6x9'), ('uiclap', 60, '6.299213x9.055118'), ('amazon_kdp', 80, '6x9')]:
            with self.subTest(provider=provider, pages=pages), patch.dict(os.environ, {'GAIDEN_STORAGE_ROOT': str(self.storage_root)}), patch.object(EditionBuild, 'qualifies_as_done', new_callable=PropertyMock, return_value=True):
                from web.printbook.models import PrintEdition
                self.edition = PrintEdition.objects.create(source=self.source, source_path=str(self.source_file), source_sha256=services.sha(self.source_file), name=f'{provider} {pages}', typography=self.profile, platform=provider, trim=trim)
                self.edition.refresh_from_db()
                interior = self._interior(version=self.edition.interiorbuild_set.count()+1)
                interior.page_count = pages
                geometry = services.estimated_cover_geometry(self.edition, pages)
                root = services.root_for(interior)
                root.mkdir(parents=True, exist_ok=True)
                pdf = root/'INTERIOR.pdf'
                pdf.write_bytes(self._proof_pdf(Decimal(geometry['trim_width_in']), Decimal(geometry['trim_height_in']), pages))
                interior.files = {'pdf': {'path': str(pdf), 'sha256': services.sha(pdf)}}
                interior.save(update_fields=['page_count', 'files'])
                services.approve_interior(self.edition)
                source_before = self.source_file.read_bytes()
                cover = services.design_cover(self.edition, layout='classic', title='Disposable front', subtitle='', author='Test Author', back_text='Disposable back', spine_text='SAVED SPINE', background_color='#FFFFFF', text_color='#000000', accent_color='#000000', cover_font_family='TeX Gyre Pagella', front_title_font_family='TeX Gyre Pagella', front_author_font_family='TeX Gyre Pagella', save_mode='draft')
                self.assertEqual(cover.status, 'DRAFT')
                tex = Path(cover.files['tex']['path']).read_text()
                self.assertEqual('SAVED SPINE' in tex, pages >= threshold)
                self.assertEqual(services.spine_editor_available(self.edition, pages), pages >= threshold)
                self.assertEqual(services.inspect_pdf_page_count(cover.files['pdf']['path']), 1)
                self.assertEqual(Decimal(cover.geometry['spine_width_in']) == 0, provider == 'uiclap' and pages < 60)
                page = cover_dashboard(RequestFactory().get('/'), self.edition.pk)
                self.assertEqual(page.status_code, 200)
                report = services.preflight(self.edition)
                self.assertEqual(report.status, 'BLOCKED')
                self.assertTrue(any(f['code'] == 'cover.proof_only' for f in report.findings))
                self.assertEqual(self.source_file.read_bytes(), source_before)
                self.assertFalse(self.edition.edition_approved_at)

for _pages in (49, 50, 59, 60, 79, 80, 150):
    setattr(CoverBoundaryTests, f'test_boundary_{_pages}_pages', lambda self, pages=_pages: self.check_boundary(pages))
