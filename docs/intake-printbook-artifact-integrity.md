# Intake and PrintBook artifact integrity

This patch depends on PR #49 at
`db3e205fceda260cc89d05ac1768d7be73169183`. It is not an integration of that
branch into main. The inherited stack changes Writer, agents and other modules
outside this patch's scope. Do not retarget or merge the stack as a unit.

## Behavior

Intake reading-PDF downloads require an intact confirmed body, a currently
approved preview and a receipt matching the edition, preview fingerprint and
PDF SHA-256. Reapproving a different preview does not authorize an older PDF.
Existing PDFs without receipts must be regenerated. Failed generation preserves
the previous PDF and receipt; interrupted publication fails closed when their
hashes do not match. No operator files are deleted.

PrintBook's existing artifact guard now uses `verified_build_file` for every
recorded READY artifact. A matching hash alone does not authorize a path outside
that build's active or legacy storage directory. Such a build invalidates the
edition through the existing invalidation flow. Valid legacy paths remain
supported by the same resolver used for preflight.

No migrations, dependency changes, Writer/Manual Bookmaker edits, external
service calls or new generation/retrieval integrations are included. Revert the
patch to roll back code; retain all operator artifacts and PDF receipts.

## Reproducible checks

With the existing Django CI environment configured:

```sh
python web/manage.py test pipeline.test_ready_pdf_integrity printbook.test_artifact_boundary printbook.test_workflow --noinput
python -m pytest -q tests/test_print_engine.py tests/test_print_engine_cli.py tests/test_printbook_manuscript.py tests/test_printbook_cover.py tests/test_printbook_uiclap_proof.py
bash scripts/ci/check_repo_hygiene.sh
python scripts/ci/scan_tracked_secrets.py
```

The regression for a matching-hash artifact outside its build fails on the
base and passes with this patch. These scoped checks do not replace the full
protected suite or remote checks.

## Unresolved production requirements

UICLAP stapled production still lacks the JPG adapter and remains blocked by
`cover.proof_only`. Editorial montage approval is not industrial approval.
This patch does not relax preflight or implement provider geometry rules.
Main and the #49 dependency chain require separate reconciliation; #45 has
independent security dependency changes, #46 adds frontmatter migrations,
and #48 changes the operating contract. None is automatically merged here.
