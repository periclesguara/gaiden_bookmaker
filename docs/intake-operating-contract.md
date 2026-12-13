# Gaiden — Intake, PrintBook and Collections

Owner decision recorded 2026-12-13. Status: target architecture and acceptance
contract, not an implemented runtime guarantee.

## Non-negotiable baseline

Capture the actual local operational commit, dirty worktree inventory, database
and storage inventory before changing anything. Back up and rehearse restore in
a disposable environment. Preserve the current Intake exactly: no redesign,
schema change, destructive migration or automatic metadata rewrite as part of
isolation. Compare the local working Intake against the remote integration
candidate; GitHub main does not yet contain the PrintBook stack.

## Three active pillars

- Intake: sole editorial entry point and source of provenance. Existing import,
  reservation, normalization, heading cleanup, external translation/manuscript
  return, metadata, frontmatter, images, EPUB creation and validation stay intact.
- PrintBook: consume eligible, integrity-checked Intake final artifacts; compose
  the physical interior, cover and platform preflight/export.
- Collections: assemble approved inputs from the Intake catalog, retaining its
  present flow until the operator explicitly requests improvements.
- Finalized projects, QA and production views are supporting capabilities, not
  a fourth product pillar.

## Preservation and archive policy

Keep all Intake works and editions, including reserved and not yet edited,
in production and completed. In particular preserve the owner's Jane Austen
English catalog, two Spanish editions and one Spanish edition in production;
verify the actual inventory locally rather than inferring IDs or quantities
from the repository. Do not impose a default seal. Keep existing editorial
metadata unchanged. MantaQuest and Wrecked Alien Machine historical editions
outside Intake are excluded from active operations but retained in place.
Do not infer provenance from seal labels, filenames, or publication state.
An uncertain record is an inventory/review item, not a deletion candidate.
Never erase or alter manuscript, EPUB, PDF, metadata, history, or reservation
records as part of catalog isolation.

## Frozen boundaries

Writer is independent. Agents and Manual BookMaker are frozen. Do not modify
their source, service contracts, dependencies, migrations or data to make
integration checks pass. Keep required historical Django app registration and
migration dependencies until an independently verified removal plan exists.
The active application must not invoke these modules, including direct URL,
admin, job, or background invocation paths. Inventory shared routes first;
do not remove a shared deterministic Intake endpoint based on its name.

No local or hosted model inference in the active Gaiden runtime: no Qwen,
Ollama, OpenAI API, other LLM provider, agent execution, automatic fallback or
provider credentials. Translation and intellectual editing happen outside
Gaiden; deterministic split/merge, file return/import and validation remain.
Authorized Google Drive/storage access is not model inference and remains
available as needed. Test with no provider credentials and with model/network
execution denied; explicitly test rejected model-action requests. Do not claim
complete isolation merely because a menu link is hidden.

## Integration and acceptance

Review the current local baseline, PRs #45/#39/#25 (security/dependencies/CI),
#44/#46 (editorial integrity/frontmatter), #40 (print contract), and the
dependent PrintBook stack #41 -> #42 -> #47. Integrate only compatible
changes, preserving local data and frozen-module files. Never merge the
historic stack indiscriminately or rewrite history. Confirm PR #47's CI
failures against its base; no bypass of required checks. The #37 prepress
branch and author-first ancestor require dependency inspection rather than
automatic import. Do not close or merge existing PRs from this policy change.

Before enabling isolation in production, require:
- Identical before/after Intake inventory, reservation counts and artifact
  hashes; verify Jane Austen in both languages, including work in progress.
- Regression tests for the exact current Intake workflow, final EPUBCheck,
  PrintBook cover/preflight, Collections, and frozen-module preservation.
- Direct-route/job and provider-denial tests, no AI credentials or egress to
  inference endpoints, and confirmed authorized storage paths.
- PostgreSQL/pgvector disposable clone, migration checks, protected CI,
  dependency/security/hygiene checks and visual smoke tests. Separate inherited
  legacy failures from new regressions; never lower the protected test suite.
- Explicit operator approval, verified backup/restore and rollback procedure.

## Deployment readiness

Deploy the validated existing Django application rather than rewrite it. Use an
isolated staging instance first, with PostgreSQL 16/pgvector, persistent
external artifact storage, pinned dependencies and a print toolchain verified
against actual builds (LuaLaTeX, Pandoc, EPUBCheck, and required fonts/tools).
Do not copy operational database credentials, manuscript files, or output
artifacts into Git or a site preview. Require authenticated access, TLS,
least-privilege storage, restricted network egress, encrypted backups, and
tested restore. The current legacy Docker configuration must not be assumed
production-ready; audit its model and network assumptions.

A private ChatGPT Site may be evaluated as a thin interface or MCP plugin
host, calling an authenticated Gaiden API with narrowly scoped permissions.
It must not replace the canonical database/storage or trigger model inference
inside Gaiden. First test a read-only synthetic catalog; then verify runtime,
network access, limits and permissions. Only after the backend is homologated
consider approved write actions and a real-data deployment. Direct hosting of
the whole Django/PostgreSQL/print stack in Sites remains unverified.
No cloud deployment is authorized or performed by this contract.
