"""Render the editable Markdown manuscript with bundled ReportLab; no scientific dependencies."""

import argparse
import html
import json
import os
import re
from pathlib import Path

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

rl_config.invariant = True
# Normalize timestamps to the actual candidate preparation day; not a publication date.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1798675200")


def inline(text):
    text = html.escape(text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<link href="\2" color="#245d77">\1</link>',
        text,
    )
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" size="8">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return text


def render(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError("Rendered manuscript generations are immutable")
    output.parent.mkdir(parents=True, exist_ok=True)
    width, height = A4
    content_width = width - 104
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "PaperTitle",
            fontName="Times-Bold",
            fontSize=22,
            leading=25,
            spaceAfter=15,
            textColor=colors.HexColor("#263230"),
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperBody",
            fontName="Times-Roman",
            fontSize=10.5,
            leading=14.8,
            spaceAfter=8,
            alignment=TA_JUSTIFY,
            splitLongWords=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperH2",
            fontName="Times-Bold",
            fontSize=15,
            leading=18,
            spaceBefore=17,
            spaceAfter=9,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperH3",
            fontName="Times-Bold",
            fontSize=11.5,
            leading=14,
            spaceBefore=11,
            spaceAfter=7,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperCaption",
            fontName="Times-Roman",
            fontSize=9,
            leading=11.8,
            spaceAfter=13,
            textColor=colors.HexColor("#3f4745"),
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperCell",
            fontName="Helvetica",
            fontSize=7.8,
            leading=10,
            spaceAfter=0,
            splitLongWords=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperCellHead",
            parent=styles["PaperCell"],
            fontName="Helvetica-Bold",
            textColor=colors.white,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperAuthor",
            fontName="Times-Roman",
            fontSize=12,
            leading=15,
            spaceAfter=11,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperReference",
            fontName="Times-Roman",
            fontSize=9.3,
            leading=12.2,
            spaceAfter=7,
            splitLongWords=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "PaperTableCaption", parent=styles["PaperCaption"], keepWithNext=True, spaceAfter=8
        )
    )
    body = []
    lines = source.read_text().splitlines()
    i = 0
    sections = []
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            body.append(Paragraph(inline(line[2:]), styles["PaperTitle"]))
            body.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#a8432d")))
            body.append(Spacer(1, 13))
            i += 1
            continue
        if line.startswith("### ") or line.startswith("## "):
            level = 3 if line.startswith("### ") else 2
            text = line[level + 1 :]
            if text == "References":
                body.append(PageBreak())
            sections.append(text)
            body.append(Paragraph(inline(text), styles["PaperH3" if level == 3 else "PaperH2"]))
            i += 1
            continue
        image = re.fullmatch(r"!\[(.+)\]\((.+)\)", line)
        if image:
            path = source.parent / image[2]
            iw, ih = ImageReader(str(path)).getSize()
            scale = min(content_width / iw, 345 / ih)
            drawing = Image(str(path), width=iw * scale, height=ih * scale)
            drawing.hAlign = "CENTER"
            caption = Paragraph(inline(image[1]), styles["PaperCaption"])
            body.append(KeepTogether([Spacer(1, 9), drawing, Spacer(1, 7), caption]))
            i += 1
            continue
        if line.startswith("| "):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [v.strip() for v in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+", v) for v in row):
                    rows.append(row)
                i += 1
            count = len(rows[0])
            first = content_width * (0.40 if count <= 4 else 0.33)
            widths = [first] + [(content_width - first) / (count - 1)] * (count - 1)
            cells = [
                [
                    Paragraph(inline(v), styles["PaperCellHead" if j == 0 else "PaperCell"])
                    for v in row
                ]
                for j, row in enumerate(rows)
            ]
            grid = LongTable(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
            grid.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263b39")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#c9cfcb")),
                    ]
                )
            )
            body.append(grid)
            body.append(Spacer(1, 8))
            continue
        paragraph = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "![")):
            paragraph.append(lines[i].strip())
            i += 1
        text = " ".join(paragraph)
        style = (
            "PaperAuthor"
            if text == "Mihir Pandya"
            else ("PaperTableCaption" if text.startswith("Table ") else "PaperBody")
        )
        if re.match(r"^\[\d+\] ", text):
            style = "PaperReference"
        body.append(Paragraph(inline(text), styles[style]))

    def page_chrome(c, doc):
        c.saveState()
        c.setFont("Helvetica", 7.5)
        c.setFillColor(colors.HexColor("#58635f"))
        c.drawString(52, height - 30, "REDSHIFTLAB  /  CONTROLLED SELECTION SHIFT")
        c.drawRightString(width - 52, height - 30, "Mihir Pandya")
        c.setStrokeColor(colors.HexColor("#d4d8d4"))
        c.line(52, 43, width - 52, 43)
        c.drawString(52, 29, "Local manuscript candidate - author review pending")
        c.drawRightString(width - 52, 29, str(doc.page))
        c.restoreState()

    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        leftMargin=52,
        rightMargin=52,
        topMargin=53,
        bottomMargin=57,
        title=lines[0].removeprefix("# "),
        author="Mihir Pandya",
        subject="Frozen DESI DR1 benchmark; local manuscript candidate, no public release",
        pageCompression=1,
    )
    doc.build(body, onFirstPage=page_chrome, onLaterPages=page_chrome, canvasmaker=canvas.Canvas)
    print(
        json.dumps(
            {"pdf": str(output), "bytes": output.stat().st_size, "section_count": len(sections)}
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    render(args.source, args.output)
