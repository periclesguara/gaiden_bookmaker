"""Adopt an already edited Intake source without creating a translation job."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from editorial.edition_renderer import EditionRenderer
from gaiden.infrastructure import storage

from . import paths


def imported_text_path(value: str) -> Path | None:
    if not value:
        return None
    source = storage.resolve_storage_path(value).resolve()
    permitted_roots = (storage.storage_root(), storage.repo_root() / "data")
    if (
        source.suffix.lower() in {".md", ".markdown", ".txt"}
        and any(source.is_relative_to(root) for root in permitted_roots)
        and source.is_file()
    ):
        return source
    return None


def _receipt_path(edition) -> Path:
    return paths.edition_build_dir(edition) / "intake-ready-manuscript.json"


def is_adopted(edition) -> bool:
    return _receipt_path(edition).is_file()


def verify_body(edition) -> None:
    try:
        receipt = json.loads(_receipt_path(edition).read_bytes())
        digest = hashlib.sha256(paths.final_md_path(edition).read_bytes()).hexdigest()
        if receipt["edition_id"] == edition.pk and receipt["sha256"] == digest:
            return
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise ValueError("O miolo confirmado no Intake está ausente ou foi alterado. Restaure a cópia aprovada.")


def _publish_immutable(destination: Path, content: bytes) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent) as staged:
        staged.write(content)
        staged.flush()
        os.fsync(staged.fileno())
        try:
            os.link(staged.name, destination)
        except FileExistsError:
            if destination.is_symlink() or destination.read_bytes() != content:
                raise ValueError(f"Já existe um artefato diferente em {destination.name}.")


def adopt_source(edition, source: Path) -> None:
    data = source.read_bytes()
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Salve o manuscrito em UTF-8 antes de continuar.") from exc
    if not decoded.strip() or "\x00" in decoded:
        raise ValueError("O manuscrito precisa conter texto válido.")
    if is_adopted(edition):
        verify_body(edition)
    _publish_immutable(paths.final_md_path(edition), data)
    receipt = {
        "edition_id": edition.pk,
        "source_name": source.name,
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    _publish_immutable(_receipt_path(edition), json.dumps(receipt).encode("utf-8"))


def verified_pdf_path(edition) -> Path | None:
    destination = paths.edition_build_dir(edition) / "BOOK.INTAKE.PDF"
    receipt_path = destination.with_name("intake-reading-pdf.json")
    try:
        if destination.is_symlink() or receipt_path.is_symlink():
            return None
        verify_body(edition)
        renderer = EditionRenderer(edition)
        if not renderer.preview_is_approved():
            return None
        manifest = renderer.verify_render()
        receipt = json.loads(receipt_path.read_bytes())
        if (
            receipt["edition_id"] == edition.pk
            and receipt["fingerprint"] == manifest["fingerprint"]
            and receipt["sha256"] == hashlib.sha256(destination.read_bytes()).hexdigest()
        ):
            return destination
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def export_pdf(edition) -> Path:
    """Build a reading PDF from the same front matter and figures as the preview."""
    verify_body(edition)
    renderer = EditionRenderer(edition)
    if not renderer.preview_is_approved():
        raise ValueError("Aprove a prévia com a capa antes de gerar o PDF.")
    manifest = renderer.verify_render()
    package_dir = renderer.preview_root / "EPUB"
    destination = paths.edition_build_dir(edition) / "BOOK.INTAKE.PDF"
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        candidate = Path(staging) / destination.name
        result = subprocess.run(
            [
                "pandoc", "--from=html", "--pdf-engine=lualatex",
                "--variable=geometry:paperwidth=6in,paperheight=9in,margin=2cm",
                "--resource-path=.", "--output", str(candidate),
                *(str(package_dir / member) for member in manifest["spine"]),
            ],
            cwd=package_dir / "text",
            capture_output=True, text=True, check=False, timeout=180,
        )
        if result.returncode:
            raise ValueError(f"Falha ao gerar o PDF de leitura: {result.stderr.strip()}")
        if (
            not renderer.preview_is_approved()
            or renderer.verify_render()["fingerprint"] != manifest["fingerprint"]
        ):
            raise ValueError("A prévia mudou durante a geração. Aprove a versão atual e tente novamente.")
        verify_body(edition)
        receipt = Path(staging) / "intake-reading-pdf.json"
        receipt.write_text(json.dumps({
            "edition_id": edition.pk,
            "fingerprint": manifest["fingerprint"],
            "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
        }), encoding="utf-8")
        os.replace(candidate, destination)
        os.replace(receipt, destination.with_name(receipt.name))
    return destination
