#!/usr/bin/env python3

from pathlib import Path
from xml.sax.saxutils import escape

import markdown
from bs4 import BeautifulSoup

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether
)

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs/p552/rapport_final.md"
OUTPUT = ROOT / "docs/p552/rapport_final.pdf"

styles = getSampleStyleSheet()

from reportlab.lib.styles import ParagraphStyle

styles.add(ParagraphStyle(
    name="Caption",
    parent=styles["Normal"],
    fontSize=9,
    leading=12,
    alignment=1,
    textColor=colors.HexColor("#475569"),
    spaceAfter=8
))


styles["Title"].textColor = colors.HexColor("#17365D")
styles["Title"].fontSize = 24
styles["Title"].leading = 30

styles["Heading1"].textColor = colors.HexColor("#17365D")
styles["Heading2"].textColor = colors.HexColor("#245A81")

styles["Normal"].fontSize = 10
styles["Normal"].leading = 15
styles["Normal"].spaceAfter = 6

story = []

html = markdown.markdown(
    SOURCE.read_text(encoding="utf-8"),
    extensions=["tables", "fenced_code"]
)

soup = BeautifulSoup(html, "html.parser")


def paragraph(text, style="Normal"):

    return Paragraph(escape(text), styles[style])


def add_image(tag):

    path = (SOURCE.parent / tag["src"]).resolve()

    if not path.is_file():
        raise FileNotFoundError(path)

    img = Image(str(path))

    ratio = min(
        170 * mm / img.imageWidth,
        110 * mm / img.imageHeight
    )

    img.drawWidth = img.imageWidth * ratio
    img.drawHeight = img.imageHeight * ratio
    img.hAlign = "CENTER"

    items = [img, Spacer(1, 3 * mm)]

    if tag.get("alt"):
        items.append(paragraph(tag["alt"], "Caption"))

    story.append(KeepTogether(items))
    story.append(Spacer(1, 4 * mm))


def add_table(tag):

    rows = []

    for row in tag.find_all("tr"):

        cells = [
            paragraph(cell.get_text(" ", strip=True))
            for cell in row.find_all(["th", "td"])
        ]

        rows.append(cells)

    if not rows:
        return

    width = 170 * mm / len(rows[0])

    table = Table(
        rows,
        colWidths=[width] * len(rows[0]),
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#DCE8F2")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F3F6FA")]),
        ("GRID", (0, 0), (-1, -1),
         0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))

    story.append(table)
    story.append(Spacer(1, 5 * mm))


for element in soup.children:

    name = getattr(element, "name", None)

    if not name:
        continue

    text = element.get_text(" ", strip=True)

    if name == "h1":

        if story:
            story.append(PageBreak())

        story.append(paragraph(text, "Title"))

    elif name in ("h2", "h3"):

        if text == "Résumé":
            story.append(PageBreak())

        story.append(paragraph(text, "Heading2"))

    elif name == "table":

        add_table(element)

    elif name in ("ul", "ol"):

        for i, item in enumerate(
            element.find_all("li"), 1
        ):

            prefix = f"{i}. " if name == "ol" else "• "

            story.append(
                paragraph(
                    prefix + item.get_text(" ", strip=True)
                )
            )

    elif element.find("img"):

        for img in element.find_all("img"):
            add_image(img)

        if text:
            story.append(paragraph(text))

    elif text:

        story.append(paragraph(text))


def footer(canvas, doc):

    canvas.saveState()

    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#64748B"))

    canvas.drawString(
        20 * mm, 12 * mm,
        "ENSA Marrakech - Projet 5G - 2026/2027"
    )

    canvas.drawRightString(
        190 * mm, 12 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


doc = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=A4,
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=20 * mm,
    bottomMargin=22 * mm,
    title="Reseau 5G prive et Network Slicing",
    author="Equipe Projet 5G"
)

doc.build(
    story,
    onFirstPage=footer,
    onLaterPages=footer
)

print("=== RAPPORT PDF ===")
print("Fichier :", OUTPUT)
print("Taille :", OUTPUT.stat().st_size, "octets")
print("GENERATION PDF : OK")
