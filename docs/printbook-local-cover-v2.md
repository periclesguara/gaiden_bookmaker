# Local PrintBook cover v2 integration

The local integration preserves the existing editorial, Writer, Intake, Collections,
frontmatter and illustrated-EPUB implementations. The approved local working tree,
not remote main, is the base.

Dependencies: the implementations through `b6c65800` were present locally, with
additional local EPUB illustration handling and fewer regression tests. Apply the
remaining `c772c70c` and `2f384fd2` fixes, then `7efda640` (PR #47). No remote merge
or push is part of this procedure.

The cover editor saves front, spine and back independently. The spine inherits the
front-title family. Its editor is suppressed below 50 pages, below 60 for UICLAP,
and below 80 for KDP paperback. Only UICLAP's stapled profile uses zero physical
spine width. Full-PDF import, versioned proofs and production preflight gates remain.

Legacy stored TeX Gyre, Libertinus Serif and Noto Serif family values are accepted
only when unchanged from saved settings and supported by the renderer. This avoids
blocking a different component's save while preserving its existing typography.
Arbitrary submitted font families remain rejected.

Validation includes real LuaLaTeX cover generation, PDF inspection and preflight
for 49, 50, 59, 60, 79, 80 and 150 pages on all three platform profiles. Fixtures
live in disposable PostgreSQL/storage; no real book is used for acceptance tests.
The local PostgreSQL toolchain is version 14, so this is not a PostgreSQL 16 claim.

`printbook.0009_alter_printedition_cover_mode` already existed locally and changes
choices only (SQL no-op). Before recording it in the editorial database, verify a
custom-format backup, restore it into an isolated database, and rehearse the exact
migration. No protected module migration or source modification is required.

Run `python web/manage.py test printbook` with the project's Python environment,
Node 20, LuaLaTeX and Poppler. The additional `test_cover_v2_local` tests cover
component isolation, legacy fonts and the platform/page-count matrix. Run the
isolated print-engine pytest suite and protected Django suites separately; retain
pre-existing protected-suite failures rather than modifying protected modules.

For rollback, preserve any newer operator edits, stop the local web server and
switch to the recovery branch containing the prior PrintBook state. Unrelated
local edits must remain in place. Do not reset hard or restore the complete
editorial database merely to reverse this source-code update. The choices-only
migration can remain applied with the old code.
