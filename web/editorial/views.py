from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from pathlib import Path
from django.utils import timezone
from django.http import JsonResponse, Http404
from django.db import transaction
from gaiden.frontmatter_templates import normalize, COPY

from editorial.models import Edition as EditorialEdition
from gaiden_portal.forms import EditionForm
from gaiden_portal.utils import (
    get_section_template_for_language,
)
from pipeline.models import BookEditionTemplate, PROJECT_ROOT
from pipeline.services import utils
from editorial.frontmatter import build_frontmatter_files, edition_pages, template_for, template_defaults
from editorial import kdp_mode
from .forms import FrontmatterTemplateForm


def _sync_template_to_edition(template: BookEditionTemplate, edition: EditorialEdition) -> None:
    edition.title = template.title
    edition.subtitle = template.subtitle
    edition.author = template.author_name
    edition.adapter = template.adapter_name
    edition.translator = template.translator_name
    edition.editor = template.editor_name
    edition.publication_year = template.publication_year
    for field, value in template.source_context().items():
        setattr(edition, field, value)
    edition.edition_copyright_holder = template.edition_copyright_holder
    edition.city = template.city_name
    edition.country = template.country_name
    edition.imprint_name = template.imprint_name
    edition.seal_name = template.seal_name or edition.seal.name
    if template.imprint_name and not edition.publisher:
        edition.publisher = template.imprint_name
    edition.frontispiece_template = template.frontispiece_text
    edition.copyright_template = template.copyright_text
    edition.about_edition_template = template.about_edition_text
    edition.about_contributor_template = template.about_contributor_text
    edition.save(
        update_fields=[
            "title",
            "subtitle",
            "author",
            "adapter",
            "translator",
            "editor",
            "publication_year",
            *template.source_context(),
            "edition_copyright_holder",
            "city",
            "country",
            "imprint_name",
            "seal_name",
            "publisher",
            "frontispiece_template",
            "copyright_template",
            "about_edition_template",
            "about_contributor_template",
        ]
    )


def _write_frontmatter_files(edition: EditorialEdition) -> None:
    base_dir = PROJECT_ROOT / "data" / "frontmatter"
    build_frontmatter_files(edition, base_dir)


def _frontmatter_files_exist(book_code: str, language: str) -> bool:
    out_dir = PROJECT_ROOT / "data" / "frontmatter" / book_code / language
    return any((out_dir / name).exists() for name in ("frontispiece.md", "copyright.md", "about_edition.md"))


def frontmatter_template_edit(request, book_code: str, language: str):
    lang = normalize(language)
    if lang not in (*COPY, "de"):
        raise Http404
    aliases = ["pt", "ptbr", "pt-br"] if lang == "ptbr" else [lang]
    edition = (
        EditorialEdition.objects.select_related("work", "language", "seal", "main_contributor")
        .filter(work__code=book_code, language__code__in=aliases)
        .first()
    )
    is_generic = edition is None
    if request.method == "POST" and request.POST.get("_preview") == "1":
        # Standalone instance: never persist a preview or send uploads to storage.
        preview = BookEditionTemplate(language=lang)
        for name in FrontmatterTemplateForm.Meta.fields:
            if name not in ("book_code", "language"):
                setattr(preview, name, request.POST.get(name, "").strip())
        if edition:
            preview.original_title = preview.original_title or edition.work.title
            preview.original_year = preview.original_year or edition.work.year
            preview.seal_name = preview.seal_name or edition.seal.name
        return JsonResponse(preview.preview_pages())

    if edition:
        template = template_for(edition, lang)
        language = edition.language.code
    else:
        template, _ = BookEditionTemplate.objects.get_or_create(
            book_code=book_code, language=lang,
            defaults={"title": book_code, "publication_year": timezone.now().year},
        )
    template.apply_language_defaults_if_empty()
    files_exist = _frontmatter_files_exist(book_code, language)
    warning = ""

    if request.method == "POST":
        form = FrontmatterTemplateForm(request.POST, instance=template)
        if form.is_valid():
            confirm_overwrite = request.POST.get("confirm_overwrite") == "1"
            if files_exist and not confirm_overwrite:
                warning = "Substituir arquivos atuais do frontmatter?"
            else:
                with transaction.atomic():
                    form.save()
                    if edition:
                        _sync_template_to_edition(template, edition)
                if edition:
                    _write_frontmatter_files(edition)
                return redirect("frontmatter_template_edit", book_code=book_code, language=language)
    else:
        form = FrontmatterTemplateForm(instance=template)
        warning = ""

    context = {
        "edition": edition,
        "is_generic": is_generic,
        "form": form,
        "frontmatter_preview": template.frontispiece_rendered,
        "copyright_preview": template.copyright_rendered,
        "language_options": BookEditionTemplate.LANG_CHOICES,
        "book_code": book_code,
        "language": lang,
        "frontmatter_files_exist": files_exist,
        "overwrite_warning": warning,
    }
    return render(request, "editorial/frontmatter_form.html", context)


def editorial_frontmatter_actions(request, edition_id: int):
    edition = get_object_or_404(EditorialEdition, pk=edition_id)

    if request.method != "POST":
        return redirect("edition_steps", edition_id=edition.id)

    action = request.POST.get("action")
    target_lang = request.POST.get("target_lang") or edition.language.code

    try:
        if normalize(target_lang) == normalize(edition.language.code):
            target_edition = edition
        else:
            target_edition = EditorialEdition.objects.get(
                work__code=edition.work.code,
                language__code=target_lang,
            )
    except EditorialEdition.DoesNotExist:
        messages.error(request, f"Edicao nao encontrada: {edition.work.code} [{target_lang}]")
        return redirect("edition_steps", edition_id=edition.id)

    if action == "rebuild_frontmatter":
        kdp_mode.build_frontmatter_files(target_edition, Path("data") / "frontmatter")
        messages.success(
            request,
            f"Frontmatter regenerado para {target_edition.work.code} [{target_edition.language.code}]",
        )
    elif action == "build_frontmatter_and_merged":
        kdp_mode.build_frontmatter_files(target_edition, Path("data") / "frontmatter")
        merged_path = kdp_mode.build_merged_kdp_source(target_edition)
        messages.success(request, f"Frontmatter + BOOK.BUILD.MD regenerados: {merged_path}")
    else:
        messages.warning(request, f"Acao desconhecida: {action}")

    return redirect("edition_steps", edition_id=edition.id)


@require_POST
def toggle_stage_lock(request, edition_id: int):
    edition = get_object_or_404(EditorialEdition, pk=edition_id)
    target_lang = utils.normalize_lang(request.POST.get("target_lang") or edition.language.code)

    if target_lang != utils.normalize_lang(edition.language.code):
        edition = get_object_or_404(
            EditorialEdition,
            work__code=edition.work.code,
            language__code=target_lang,
        )

    lock_name = request.POST.get("lock_name") or ""
    value = request.POST.get("value")
    if lock_name not in ("lock_translate", "lock_refine", "lock_polish"):
        messages.error(request, f"Lock invalido: {lock_name}")
        return redirect(request.META.get("HTTP_REFERER", "/"))

    lock_value = value == "1"
    if lock_value:
        for other in ("lock_translate", "lock_refine", "lock_polish"):
            if other != lock_name:
                setattr(edition, other, False)
    setattr(edition, lock_name, lock_value)
    update_fields = [lock_name]
    if lock_value:
        update_fields.extend(
            [other for other in ("lock_translate", "lock_refine", "lock_polish") if other != lock_name]
        )
    edition.save(update_fields=update_fields)
    state = "ON" if lock_value else "OFF"
    messages.success(
        request,
        f"{lock_name}={state} para {edition.work.code} [{edition.language.code}]",
    )
    return redirect(request.META.get("HTTP_REFERER", "/"))


def edition_edit(request, edition_id: int):
    edition = get_object_or_404(EditorialEdition, pk=edition_id)
    form = EditionForm(request.POST if request.method == "POST" else None, instance=edition)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save()
            template = template_for(edition, edition.language.code)
            fields = template_defaults(edition)
            for name in ("title", "subtitle", "author_name", "adapter_name", "editor_name",
                         "publication_year", "city_name", "country_name", "seal_name", "imprint_name"):
                setattr(template, name, fields[name])
            template.save()
        return redirect("edition_edit", edition_id=edition.id)

    pages = edition_pages(edition)
    country_label = edition.country
    about_template = get_section_template_for_language("about_edition", edition.language_code)

    about_context = {
        "edition": edition,
        "country_label": country_label,
        "about_edition_text": edition.about_edition_text,
    }
    context = {
        "edition": edition,
        "form": form,
        "frontispiece_preview": pages["frontispiece"],
        "copyright_preview": pages["copyright"],
        "about_edition_preview": render_to_string(
            about_template,
            about_context,
        ),
    }
    return render(request, "gaiden/edition_form.html", context)


def frontispiece_preview(request, edition_id: int):
    edition = get_object_or_404(EditorialEdition, pk=edition_id)
    frontispiece_md = edition_pages(edition)["frontispiece"]
    return render(
        request,
        "gaiden/frontispiece_preview.html",
        {
            "edition": edition,
            "frontispiece_md": frontispiece_md,
        },
    )
