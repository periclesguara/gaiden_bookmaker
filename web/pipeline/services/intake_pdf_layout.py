"""Print pagination for the approved Intake spine, independent of EPUB CSS."""
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image


def _run(command, **kwargs):
    result = subprocess.run(command, capture_output=True, text=True, timeout=180, **kwargs)
    if result.returncode:
        raise ValueError(f"Falha na diagramação do PDF: {result.stderr.strip()}")
    return result.stdout


def _asset(package, page, value):
    path = (page.parent / value).resolve()
    if not path.is_relative_to(package.resolve()) or not path.is_file():
        raise ValueError("Imagem da prévia ausente ou fora do pacote aprovado.")
    return path


def _tex_path(path):
    # Assets are copied to controlled names before they enter TeX.
    return str(path).replace("\\", "/")


def build_pdf(package: Path, spine: list[str], destination: Path, *, language: str):
    staging = destination.parent
    pieces = []
    image_index = 0
    # Distribution marks belong only to editions explicitly identified as free.
    copyright_page = package / "text" / "copyright.xhtml"
    copyright_text = BeautifulSoup(copyright_page.read_text(encoding="utf-8"), "html.parser").get_text(" ") if copyright_page.exists() else ""
    free_rinobooks = "rinobooks" in copyright_text.lower() and "edição digital gratuita" in copyright_text.lower()
    for member in spine:
        page = (package / member).resolve()
        if not page.is_relative_to(package.resolve()):
            raise ValueError("Página fora do pacote aprovado.")
        soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
        body = soup.body
        if body is None:
            raise ValueError("Página da prévia sem conteúdo editorial.")
        for node in body.find_all(True):
            node.attrs.pop("epub:type", None)
        body.attrs.pop("epub:type", None)
        name = page.name
        replacements = {}
        for image in body.find_all("img"):
            source = _asset(package, page, image.get("src", ""))
            image_index += 1
            copied = staging / f"asset{image_index:04d}{source.suffix.lower()}"
            copied.write_bytes(source.read_bytes())
            token = f"GAIDENIMAGE{image_index:04d}TOKEN"
            if name == "cover.xhtml":
                with Image.open(copied) as cover:
                    wide = cover.width / cover.height >= 6 / 9
                size = "height=\\paperheight" if wide else "width=\\paperwidth"
                replacements[token] = (
                    r"\thispagestyle{empty}\AddToShipoutPictureBG*{\AtPageCenter{"
                    r"\makebox(0,0){\includegraphics[" + size + "]{" + _tex_path(copied)
                    + r"}}}}\null\clearpage"
                )
            else:
                replacements[token] = (
                    r"\par\begin{center}\includegraphics[width=\linewidth,height=.62\textheight,keepaspectratio]{"
                    + _tex_path(copied) + r"}\end{center}\par"
                )
            image.replace_with(token)
        for figure in body.find_all("figure"):
            figure.name = "div"  # Fixed placement; no floating figures or invented captions.
        if name == "cover.xhtml":
            if not replacements:
                raise ValueError("A capa aprovada não contém uma imagem.")
            pieces.extend(replacements.values())
            continue
        fragment = _run(["pandoc", "--from=html", "--to=latex", "--wrap=none"], input=str(body))
        for token, replacement in replacements.items():
            fragment = fragment.replace(token, replacement)
        opening = re.fullmatch(r"chapter_(\d+)_opening\.xhtml", name)
        # Match the reference: every spine item starts on the next available
        # page. Never insert a blank verso or merge the illustration with prose.
        pieces.append(r"\clearpage")
        if name in {"title_page.xhtml", "frontispiece.xhtml", "the_end.xhtml"}:
            pieces.append(r"\null\vfill\begin{center}" + fragment + r"\end{center}\vfill\null")
        elif opening:
            pieces.append(r"\begin{center}" + fragment + r"\end{center}")
        else:
            pieces.append(fragment)


    document = staging / "book.md"
    document.write_text("\n\n".join("```{=latex}\n" + p + "\n```" for p in pieces), encoding="utf-8")
    header = staging / "layout.tex"
    distribution = r"""
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyfoot[C]{\scriptsize\thepage\\\sffamily Venda proibida · RinoBooks · rinobooks.com}
\AddToShipoutPictureBG{\ifnum\value{page}>1
  \AtPageCenter{\makebox(0,0){\rotatebox{48}{\textcolor{black!9}{\sffamily\bfseries\fontsize{25}{30}\selectfont RINOBOOKS — EDIÇÃO GRATUITA}}}}
\fi}
""" if free_rinobooks else ""
    header.write_text(r"""
\usepackage{graphicx}
\usepackage{eso-pic}
\usepackage{microtype}
\setlength{\parindent}{1.2em}
\setlength{\parskip}{0pt}
\linespread{1.12}
\setlength{\emergencystretch}{2em}
\clubpenalty=10000
\widowpenalty=10000
\displaywidowpenalty=10000
\pagestyle{plain}
""" + distribution, encoding="utf-8")
    lang = {"ptbr": "pt-BR", "pt-br": "pt-BR", "en_us": "en-US"}.get(language, language)
    _run([
        "pandoc", str(document), "--from=markdown+raw_tex", "--pdf-engine=lualatex",
        "--variable=documentclass:book", "--variable=classoption:twoside", "--variable=classoption:openany",
        "--variable=fontsize:11pt",
        "--variable=geometry:paperwidth=6in,paperheight=9in,inner=22mm,outer=17mm,top=18mm,bottom=20mm",
        "--metadata", f"lang={lang}", "--include-in-header", str(header),
        "--output", str(destination),
    ], cwd=staging)
