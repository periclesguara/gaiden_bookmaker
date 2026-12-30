# Intake / PrintBook isolation — 2026-12-30

## Exact base and scope
Main e05d7fc471c5d9affe9208772fc8f5f29c13cb6a lacks web/intake and web/printbook. This focused draft depends on PR #50 (6896f7dbbd5dd598b1ea847c7c1aefb2da4bde16), not a proposal to integrate its ancestors into main. No prior PR superseded or retargeted.

## File-by-file audit
| Path | Finding / disposition |
| --- | --- |
| web/gaiden_portal/settings.py | Remove unconditional Writer and ManualAI app registration. |
| web/gaiden_portal/urls.py | Remove eager include of Writer and ManualAI URLconfs. |
| gaiden/application/dashboard/home.py | Remove unconditional Manuscript ORM import/count and both frozen module cards. |
| web/intake/templates/intake/home.html | Optional reverse replaces mandatory Writer library route. No active link. |
| web/pipeline/templates/pipeline/dashboard.html, production_dashboard.html, writer_intake_assets.html | Optional reverse replaces Writer navigation. |
| web/editorial/templates/editorial/frontmatter_form.html | Same conditional navigation for historical provenance. |
| web/intake/services/catalog.py | Depends on editorial Work/Edition and pipeline IntakeItem, not Writer. Unchanged. |
| web/printbook/catalog.py, services.py, views.py | Uses editorial EditionBuild and print engine, not Writer or ManualAI. Unchanged. |
| web/pipeline/services/writer_intake_handoff.py | Frozen Writer-initiated bridge has two lazy imports of StoryProject; sole production caller is Writer view, inactive in active URLconf. Retained for old tests. |
| web/pipeline/services/writer_edition_workflow.py, web/editorial/views.py | Previously imported Writer-origin records retain provenance and hash checking via editorial records/artifacts; no Writer ORM required. |
| editorial, pipeline, printbook, collections migrations | No migration dependency on Writer or ManualAI found; no migration modified/generated. |
| web/gaiden_portal/settings_legacy_tests.py, settings_legacy_ci.py, urls_legacy_ci.py | Historical test profiles preserve existing registrations and UI assertions; never deploy them. |
| .github/workflows/ci.yml, architecture-ci.yml | Protected test labels and minimum preserved; historical suite uses explicit test-only profiles and active smoke test is additional. Architecture CI gets the same nonfunctional test-only Django secret placeholder as Main CI. |
| web/gaiden_portal/test_active_isolation.py | Fresh interpreter denies imports of both frozen apps and gaiden.writer_engine; checks Django, active routes, absent legacy namespaces and renders home, Intake, PrintBook with mocked ORM. |

Neither web/writer/, web/manual_ai/ nor gaiden/writer_engine/ is modified. No new external calls, agents, RAG, embeddings, pgvector dependency, data deletion, migrations or runtime artifact changes. Existing author_studio schema/migration and unrelated legacy pipeline execution routes are outside this first step; no claim of their retirement or pgvector removal.

## Heading Cleaner decision: KEEP (mechanical)
- Normalize (gaiden/application/pipeline/normalization.py, normalize_text_v2) canonicalizes chapter notation and text.
- Heading Cleaner (web/pipeline/services/heading_cleaner.py, _clean_normalized_text) additionally removes leading TOC blocks, noise and adjacent duplicate headings, preserving repeated numbering after prose. Writes heading_cleaner/clean.txt and report.
- Split (web/pipeline/views.py, chapter_translation_split and manual_translation_export) consumes that file; chapter_translation.py hash-binds source and units.
- Return (chapter_translation.py, _validate_unit_return and merge_chapter_returns) validates chapter headings and imported units; it does not perform identical source cleanup.
- Already-ready manuscripts retain existing bypass contract. Keep stage and artifact path unchanged; no behavior change to Headings Cleaner.

## Local evidence and limits
Python 3.12.16, CI dependencies installed in disposable environment. Source snapshot was fetched through GitHub connector (not full clone). No operational database or external services accessed.
- python web/manage.py check: PASS.
- python web/manage.py test gaiden_portal.test_active_isolation pipeline.test_heading_cleaner --noinput --verbosity 2: 3 passed, no DB needed.
- Regression reproduced with original settings: AssertionError: Forbidden active import: web.writer; same test passed after removing registrations.
- Python compile of changed modules: PASS.
- Full-tree tracked-path hygiene: PASS (paths from exact GitHub tree).
- Secret scanner on locally fetched source and modified files: PASS; not full scan because snapshot omitted frozen and binary files.
- Full protected suite, clean PostgreSQL migration, drift, pending migrations and dependency audit not executed locally. CI must supply evidence. Base #50 workflows were queued at inspection.
- No end-to-end production or industrial print validation claimed.

## Recovery
Revert this focused commit only to restore prior topology. Do not delete historical database tables, provenance, manuscripts, PDFs or final EPUBs. Existing Writer-origin artifacts remain in Intake-owned asset lane. Do not deploy historical test settings. Draft only; no merge until protected, security and migration gates pass and underlying chain is approved.
