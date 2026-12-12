"""Dynamic editorial pages. No database, network or language model required."""
import re
from hashlib import sha256

TITLE = "{title_page}"
RIGHTS = "{rights_page}"

# Country codes are editorial input, never inferred from the language or city.
COUNTRIES = {
    "US": ("in the United States", "en los Estados Unidos", "nos Estados Unidos"),
    "BR": ("in Brazil", "en Brasil", "no Brasil"),
    "ES": ("in Spain", "en España", "na Espanha"),
    "PT": ("in Portugal", "en Portugal", "em Portugal"),
    "GB": ("in the United Kingdom", "en el Reino Unido", "no Reino Unido"),
    "CA": ("in Canada", "en Canadá", "no Canadá"),
    "MX": ("in Mexico", "en México", "no México"),
    "AR": ("in Argentina", "en Argentina", "na Argentina"),
    "FR": ("in France", "en Francia", "na França"),
    "DE": ("in Germany", "en Alemania", "na Alemanha"),
    "IT": ("in Italy", "en Italia", "na Itália"),
    "AU": ("in Australia", "en Australia", "na Austrália"),
}

COPY = {
    "en": dict(
        language="English", by="by", heading="Copyright",
        original="Original work by {author}.", source="Source text",
        date="First published in {original_year}.",
        domain="The original work is in the public domain {territory}.",
        adaptation="This edition has been edited and adapted for contemporary readers, "
                   "preserving the meaning, literary character and essential elements of the original work.",
        rights="All rights reserved in the original editorial contributions to this edition.",
        combined="Edited and adapted by", editor="Edited by", adapter="Adapted by",
        labels=("Imprint", "Place of publication", "Edition year", "Language",
                "Editor", "Editorial adaptation", "Translation"),
    ),
    "es": dict(
        language="Español", by="de", heading="Derechos de autor",
        original="Obra original de {author}.", source="Texto de referencia",
        date="Primera publicación en {original_year}.",
        domain="La obra original es de dominio público {territory}.",
        adaptation="Esta edición se ha revisado y adaptado para el lector contemporáneo, "
                   "respetando el sentido, el carácter literario y los elementos esenciales de la obra original.",
        rights="Todos los derechos reservados sobre las aportaciones editoriales originales de esta edición.",
        combined="Edición y adaptación de", editor="Edición de", adapter="Adaptación de",
        labels=("Sello editorial", "Lugar de publicación", "Año de edición", "Idioma",
                "Editor", "Adaptación editorial", "Traducción"),
    ),
    "ptbr": dict(
        language="Português", by="de", heading="Direitos autorais",
        original="Obra original de {author}.", source="Texto de referência",
        date="Publicada pela primeira vez em {original_year}.",
        domain="A obra original está em domínio público {territory}.",
        adaptation="Esta edição foi revisada e adaptada para o leitor contemporâneo, "
                   "preservando o sentido, o caráter literário e os elementos essenciais da obra original.",
        rights="Todos os direitos reservados sobre as contribuições editoriais originais desta edição.",
        combined="Edição e adaptação de", editor="Edição de", adapter="Adaptação de",
        labels=("Selo editorial", "Local de publicação", "Ano da edição", "Idioma",
                "Editor", "Adaptação editorial", "Tradução"),
    ),
}


def normalize(code):
    code = (code or "").lower().replace("_", "-")
    return "ptbr" if code in ("pt", "pt-br", "ptbr") else code


def join(*values, sep="\n\n"):
    return sep.join(v for v in values if v)


def render_pages(code, context):
    lang = normalize(code)
    copy = COPY[lang]

    def get(key):
        return str(context.get(key) or "").strip()

    author, editor, adapter = get("author"), get("editor"), get("adapter")
    place = join(get("city"), get("country"), sep=", ")
    seal = get("seal") or get("imprint")
    if editor and editor == adapter:
        credits = join(copy["combined"], editor, sep="  \n")
    else:
        credits = join(*(join(copy[key], get(key), sep="  \n")
                         for key in ("editor", "adapter") if get(key)))
    title = join(get("title"), get("subtitle"),
                 f"{copy['by']} {author}" if author else "", credits,
                 seal, join(place, get("year"), sep=" · "))

    ref = get("original_title")
    if ref and author:
        ref += f" {copy['by']} {author}"
    source = join(ref, get("source_name"), get("source_url"), sep="  \n")
    territory = COUNTRIES.get(get("public_domain_country"))
    domain = copy["domain"].format(territory=territory[("en", "es", "ptbr").index(lang)]) if territory else ""
    fields = (seal, place, get("year"), copy["language"], editor, adapter, get("translator"))
    details = "  \n".join(f"{label}: {value}" for label, value in zip(copy["labels"], fields) if value)
    rights = join(
        get("title"),
        copy["original"].format(author=author) if author else "",
        copy["source"] + ":  \n" + source if source else "",
        copy["date"].format(original_year=get("original_year")) if get("original_year") else "",
        domain,
        copy["adaptation"] if adapter else "",
        join("Copyright ©", get("year"), get("copyright_holder"), sep=" ") if get("year") else "",
        copy["rights"] if get("copyright_holder") else "",
        details,
    )
    return {"title_page": title, "rights_page": rights}


def substitute(template, context):
    # Only plain names, no attribute access, expressions or format specifications.
    return re.sub(r"\{(\w+)\}", lambda m: str(context.get(m[1]) or ""), template)



# Exact pre-change defaults only. Never infer "automatic" from a substring.

LEGACY = {
    "frontispiece_text": {
        "7563c10998b3f722c9b981e6ad29c69ca5aa6bd8224c2a58a65ad2e96a9f170a",
        "2023de9c4a77b673b3e9f720e1ce51325e146f9e81d61086fcdd1f2bc0bbd672",
        "76c22f15d3e670d18fa557bf3152d23cb416fba2e116d54703169426ceeaa1d9",
        "1257e71bba1d757c425a808764699a9763e40a1c70b6180f2134baaa400d00ad",
    },
    "copyright_text": {
        "88a494ca1e2bd3b94020bebd3ba01efd1438e9b2b41598fdc5c636cc812cc108",
        "03318effd851ec000ff4def3440d67cda79c69c89ec82f7d511dcd150ddbf885",
        "c603c46b78ce375a39569bbc64b5df518f5db4c4964f431e26dd5c1318c3f367",
        "eab2687e751c660b736b666f891cb959f4e034fd9f0a6e7dab3737e66895c216",
        "7ab5a3209c387eaf65d6cfde641af4ed0b57c4fa2c9f058fa62dc718a5c33a9b",
    },
}


def automatic(value, field):
    value = (value or "").strip()
    marker = TITLE if field == "frontispiece_text" else RIGHTS
    return not value or value == marker or sha256(value.encode()).hexdigest() in LEGACY[field]
