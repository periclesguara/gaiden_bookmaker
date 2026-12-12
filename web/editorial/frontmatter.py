from __future__ import annotations

from pathlib import Path
from typing import Dict

from editorial.models import Edition
from gaiden.frontmatter_templates import COPY, automatic, normalize
from pipeline.models import BookEditionTemplate


def template_defaults(edition):
    work = edition.work
    return {
        "title": edition.title or work.title,
        "subtitle": edition.subtitle,
        "author_name": edition.author or work.author.name,
        "publication_year": edition.publication_year,
        "city_name": edition.city,
        "country_name": edition.country,
        "seal_name": edition.seal_name or edition.seal.name,
        "imprint_name": edition.imprint_name,
        "editor_name": edition.editor,
        "adapter_name": edition.adapter,
        "translator_name": edition.translator,
        "edition_copyright_holder": edition.edition_copyright_holder,
        "frontispiece_text": edition.frontispiece_template,
        "copyright_text": edition.copyright_template,
        "about_edition_text": edition.about_edition_template,
        "about_contributor_text": edition.about_contributor_template,
        "collaborator_name": edition.main_contributor.name if edition.main_contributor else "",
        **edition.source_context(),
        "original_title": edition.original_title or work.title,
        "original_year": edition.original_year or work.year,
    }


def template_for(edition, code):
    lang = normalize(code)
    qs = BookEditionTemplate.objects.filter(book_code=edition.work.code)
    aliases = ["pt", "pt-br", "ptbr"] if lang == "ptbr" else [lang]
    row = qs.filter(language__in=aliases).order_by("pk").first()
    defaults = template_defaults(edition)
    if not row:
        if normalize(edition.language.code) != lang:
            # Never inherit a translation, custom text or rights from a different edition.
            defaults = dict(title=edition.work.title, author_name=edition.work.author.name,
                            publication_year=edition.publication_year,
                            original_title=edition.work.title, original_year=edition.work.year)
        return qs.get_or_create(language=lang, book_code=edition.work.code, defaults=defaults)[0]
    if normalize(edition.language.code) == lang:
        # Pre-migration templates may lack source details and explicit credits.
        for key, value in defaults.items():
            if key in ("frontispiece_text", "copyright_text") and automatic(getattr(row, key), key):
                if not automatic(value, key):
                    setattr(row, key, value)
            elif not getattr(row, key) and value:
                setattr(row, key, value)
    return row


def language_display(code: str) -> str:
    mapping = {
        "en": "English",
        "de": "Deutsch",
        "es": "Español",
        "ptbr": "Português",
        "pt-br": "Português",
    }
    return mapping.get(code, code)


def build_context(edition: Edition) -> dict:
    language_code = edition.language.code
    imprint = edition.imprint_name or edition.publisher or edition.seal_name
    seal = edition.seal_name or edition.seal.name or imprint
    publisher = edition.publisher or edition.imprint_name or ""
    title = edition.title or getattr(getattr(edition, "work", None), "title", "")
    subtitle = edition.subtitle or ""
    author = edition.author or getattr(getattr(edition, "work", None), "author", None)
    if hasattr(author, "name"):
        author = author.name

    return {
        "book_code": getattr(getattr(edition, "work", None), "code", ""),
        "language": language_code,
        "imprint": imprint,
        "seal": seal,
        "copyright_holder": edition.edition_copyright_holder,
        **edition.source_context(),
        "original_title": edition.original_title or edition.work.title,
        "original_year": edition.original_year or edition.work.year,
        "title": title,
        "subtitle": subtitle,
        "author": author or "",
        "adapter": edition.adapter or "",
        "translator": edition.translator or "",
        "editor": edition.editor or "",
        "year": edition.publication_year,
        "city": edition.city,
        "country": edition.country,
        "publisher": publisher,
        "language_display": language_display(language_code),
    }


def render_template(tpl: str, ctx: dict) -> str:
    try:
        return tpl.format(**ctx)
    except KeyError as exc:
        return f"[MISSING {exc}] {tpl}"


def edition_pages(edition):
    model = BookEditionTemplate(language=normalize(edition.language.code), **template_defaults(edition))
    return model.preview_pages()


def uses_title_page(edition):
    return normalize(edition.language.code) in COPY and automatic(
        edition.frontispiece_template, "frontispiece_text"
    )


def render_frontmatter(edition: Edition) -> Dict[str, str]:
    ctx = build_context(edition)
    language = normalize(edition.language.code)
    headings = {
        "en": {
            "frontispiece": "Frontispiece",
            "copyright": "Copyright",
            "about_edition": "About this Edition",
            "about_contributor": "About the Contributors",
        },
        "de": {
            "frontispiece": "Frontispiz",
            "copyright": "Copyright",
            "about_edition": "Über diese Ausgabe",
            "about_contributor": "Über die Mitwirkenden",
        },
        "es": {
            "frontispiece": "Frontispicio",
            "copyright": "Copyright",
            "about_edition": "Sobre esta edición",
            "about_contributor": "Sobre los colaboradores",
        },
        "ptbr": {
            "frontispiece": "Frontispício",
            "copyright": "Copyright",
            "about_edition": "Sobre esta edição",
            "about_contributor": "Sobre os colaboradores",
        },
        "pt-br": {
            "frontispiece": "Frontispício",
            "copyright": "Copyright",
            "about_edition": "Sobre esta edição",
            "about_contributor": "Sobre os colaboradores",
        },
    }.get(language, {
        "frontispiece": "Frontispiece",
        "copyright": "Copyright",
        "about_edition": "About this Edition",
        "about_contributor": "About the Contributors",
    })
    fm: Dict[str, str] = {}

    pages = edition_pages(edition)
    for key, body in pages.items():
        heading = "# " + (COPY[language]["heading"] if key == "copyright" and language in COPY else headings[key])
        if key == "frontispiece" and uses_title_page(edition):
            # A real chapter heading prevents Pandoc from injecting another book title.
            title, _, rest = body.partition("\n\n")
            heading = f'# {title} {{.unnumbered .unlisted style="text-align: center;"}}'
            body = '::: {.titlepage style="text-align: center;"}\n\n' + rest + "\n\n:::"
        fm[key] = f"{heading}\n\n{body}\n\n::: pagebreak\n"

    if edition.about_edition_template:
        fm["about_edition"] = (
            f"# {headings['about_edition']}\n\n"
            + render_template(edition.about_edition_template, ctx)
            + "\n\n::: pagebreak\n"
        )

    if edition.about_contributor_template:
        fm["about_contributor"] = (
            f"# {headings['about_contributor']}\n\n"
            + render_template(edition.about_contributor_template, ctx)
            + "\n\n::: pagebreak\n"
        )

    return fm


def build_frontmatter_files(edition: Edition, base_dir: Path) -> None:
    book_code = getattr(getattr(edition, "work", None), "code", "")
    language_code = edition.language.code
    out_dir = base_dir / book_code / language_code
    out_dir.mkdir(parents=True, exist_ok=True)

    fm = render_frontmatter(edition)
    for key, value in fm.items():
        (out_dir / f"{key}.md").write_text(value, encoding="utf-8")


def build_merged_frontmatter(edition: Edition) -> str:
    fm = render_frontmatter(edition)
    order = ["frontispiece", "copyright", "about_edition", "about_contributor"]
    merged = ""
    for key in order:
        if key in fm:
            merged += fm[key].rstrip() + "\n\n"
    return merged.rstrip() + "\n"
