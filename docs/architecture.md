# Gaiden architecture

## Active application

Gaiden has two deliberate layers:

- `gaiden/` contains reusable editorial processing code and command-line tools;
- `web/` contains the Django operator application.

The Django project is `web/gaiden_portal` and installs two first-party apps:

- `editorial`: canonical works, editions, contributors, metadata, frontmatter,
  and editorial artifacts;
- `pipeline`: jobs, runs, source selection, build paths, and operator flows.

Reusable business logic belongs in service modules. Views should coordinate
HTTP input and output rather than implement filesystem or editorial rules.

### Modular operator navigation

The default-branch dashboard is the single operator entrypoint and separates
navigation into Writer, Intake, Bookmaker Manual/AI, and finalized-project
areas. These links target the current default-branch routes: the modern Writer,
the canonical edition list, pipeline jobs, and the read-only DONE projection on
the dashboard. Loading the dashboard is read-only and never starts Writer,
Qwen, embedding, RAG, or pipeline work.

The former `refactor/module-boundaries-writer-manual-intake-v1` branch and
`ac9e69c6` were historical UI references only. They are not an integration
base, and their retired applications, models, migrations, routes, and Writer
implementation are not part of the active architecture.

### Writer engine phase 1

`gaiden/writer_engine/` is a reusable, UI-independent draft-generation layer.
It owns deterministic corpus discovery and chunking, atomic vector-index
serialization, retrieval, prompt boundaries, Qwen client coordination, and
originality checks. It does not own canonical promotion or final builds.

Generation and embeddings use separate configurable OpenAI-compatible local
services. Qwen3.5-9B is the default generation model and
Qwen3-Embedding-0.6B is the default retrieval model. Corpus files, model
weights, indexes, requests, drafts, and audit sidecars remain external runtime
artifacts. The reusable engine remains independent of Django. The staff-only `writer`
application adds source manifests, story projects, Fiction creative bibles,
Nonfiction operator text and per-chapter source guidance, chapter parameters,
immutable generation sessions, and explicit editorial finalization. Nonfiction
generation preserves the operator thesis, accepts citations only for retrieved
chunk IDs, and renders those IDs as auditable source notes. Supporting-cast
continuity is versioned for Fiction: RAG-assisted updates create immutable
revision records, while each generation session stores the exact cast snapshot
and hash that governed its output. Its external file-treatment and deployment
contract is defined in
`docs/writer-workflow.md`.

## Runtime data boundary

Git is the source-of-truth for code, migrations, tests, small fixtures,
configuration templates, and documentation. It is not the canonical store for:

- manuscripts or chunks;
- generated EPUB, PDF, Markdown, images, or covers;
- databases, backups, logs, credentials, or operator exports.

Runtime artifacts belong under the configured external storage. Paths under
`data/` are compatibility locations and must remain ignored unless a small,
reviewed fixture is intentionally added under a dedicated fixture directory.

## Compatibility inventory

The following names indicate compatibility code, not automatic deletion
candidates:

- modules suffixed `_2025.py`;
- `setup_translate_2025.sh`;
- book-specific build and normalization scripts;
- `web/gaiden_portal/settings_sqlite.py`.

Before removal, each item must have its callers searched, its replacement
identified, and a rollback commit recorded. New production paths must not add
dependencies on these compatibility modules.

## Quality gates

Every pull request must pass:

1. repository hygiene and current-tree secret scanning;
2. Python and shell syntax checks;
3. PostgreSQL 16 plus pgvector clean migration;
4. migration drift and pending-migration checks;
5. at least the protected Django test baseline;
6. dependency vulnerability auditing.

The minimum test count is a regression guard, not a coverage target. New or
changed behavior must add direct tests.

## Change boundaries

Migration repair, runtime-data cleanup, compatibility-code retirement, and
feature integration are separate review units. Persistent data is never
deleted merely to make model state match source code.

### Dynamic title and copyright pages

Open **Editorial → Frontmatter** for the target work and language. English,
Spanish and Brazilian Portuguese use the automatic markers `{title_page}`
and `{rights_page}`. The form previews changes without saving. Restore both
markers with **Restaurar modelos automáticos**, then save and confirm any
file replacement. Changing language leaves custom templates intact. Exact
historical defaults are recognized by a digest after trimming the ends.
Manual notices in the database stay editable. Import any file-only custom
notices into the form before rebuilding. The Markdown builder renders the two
pages from the database and keeps optional About files. Rebuild existing
exports explicitly after edits. This does not republish existing books.

The edition's Language relation chooses the rendering language. Work.title
and Work.year supply original title and first publication year unless overridden.
Check both before publication. The explicit seal label takes precedence over
the related seal. The work/language template remains shared across seals, so
review editions sharing a work and language before saving. Use explicit editor,
adapter and rights holder fields. Missing holder yields a year-only notice.
The source name and URL are optional. The confirmed territory selector covers
12 countries, one per edition. It is a manual editorial confirmation. Neither
publication country, language nor Work.is_public_domain establishes clearance.
There is no automatic legal verification. German retains its existing model.

The reusable copy lives in gaiden/frontmatter_templates.py. The editorial and
pipeline migrations add nullable source metadata and adjust edition defaults.
No data migration runs. Rehearse against a disposable database first:

    python web/manage.py migrate --plan
    python web/manage.py migrate --noinput
    python web/manage.py migrate --check
    python web/manage.py makemigrations --check --dry-run
    python web/manage.py test editorial pipeline writer --noinput

Before persistent deployment back up the database and external editorial files.
For rollback restore the pre-deployment code and matching verified backup.
Export newly entered metadata first, since reversing the migrations drops
the new columns. Do not reverse migrations on a live database without review.
