from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "SCHLENKER_REV13_8_Final_Engineering_Verification_Report.pdf"
SOURCES = [
    HERE / "REV13_8_Final_Engineering_Verification_Report.md",
    HERE / "REV13_8_compile_report.md",
    HERE / "REV13_8_conformity_matrix.md",
    HERE / "REV13_8_change_log.md",
    HERE / "REV13_8_open_points.md",
    HERE / "REV13_8_FAT_SAT_checklist.md",
]


def register_font() -> str:
    candidates = [
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            pdfmetrics.registerFont(TTFont("ReportFont", str(candidate)))
            return "ReportFont"
    return "Helvetica"


FONT = register_font()
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontName=FONT, fontSize=20, leading=24, textColor=colors.HexColor("#14395B"), alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle(name="SectionTitle", parent=styles["Heading1"], fontName=FONT, fontSize=14, leading=17, textColor=colors.HexColor("#14395B"), alignment=TA_LEFT, spaceBefore=3, spaceAfter=9))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName=FONT, fontSize=15, leading=18, textColor=colors.HexColor("#14395B"), spaceBefore=8, spaceAfter=6))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName=FONT, fontSize=11.5, leading=14, textColor=colors.HexColor("#1C5D8F"), spaceBefore=7, spaceAfter=4))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName=FONT, fontSize=8.5, leading=11, textColor=colors.HexColor("#202832"), spaceAfter=4))
styles.add(ParagraphStyle(name="Bulletx", parent=styles["BodyText"], fontName=FONT, fontSize=8.5, leading=11, leftIndent=12, firstLineIndent=-7, spaceAfter=2))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName=FONT, fontSize=6.5, leading=8, textColor=colors.HexColor("#202832")))
styles.add(ParagraphStyle(name="TableHeader", parent=styles["BodyText"], fontName=FONT, fontSize=6.7, leading=8, textColor=colors.white, alignment=TA_LEFT))


def inline(text: str) -> str:
    value = html.escape(text.strip())
    value = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", value)
    value = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", value)
    return value


def flush_table(rows: list[list[str]], story: list) -> None:
    if not rows:
        return
    cols = max(len(row) for row in rows)
    norm = [row + [""] * (cols - len(row)) for row in rows]
    data = []
    for ridx, row in enumerate(norm):
        style = styles["TableHeader"] if ridx == 0 else styles["Smallx"]
        data.append([Paragraph(inline(cell), style) for cell in row])
    usable = landscape(A4)[0] - 28 * mm
    if cols == 2:
        widths = [usable * 0.28, usable * 0.72]
    elif cols == 4:
        widths = [usable * 0.24, usable * 0.36, usable * 0.12, usable * 0.28]
    elif cols == 5:
        widths = [usable * 0.17, usable * 0.18, usable * 0.31, usable * 0.10, usable * 0.24]
    else:
        widths = [usable / cols] * cols
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1C5D8F")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#AEBBC7")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F9")]),
    ]))
    story.extend([table, Spacer(1, 5)])
    rows.clear()


def add_markdown(path: Path, story: list, first: bool) -> None:
    if not first:
        story.append(PageBreak())
    table_rows: list[list[str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                continue
            table_rows.append(cells)
            continue
        flush_table(table_rows, story)
        if not line.strip():
            story.append(Spacer(1, 2))
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), styles["ReportTitle"] if first else styles["SectionTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), styles["H1x"]))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:]), styles["H2x"]))
        elif re.match(r"^\d+\. ", line):
            story.append(Paragraph(inline(line), styles["Bulletx"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + inline(line[2:]), styles["Bulletx"]))
        else:
            story.append(Paragraph(inline(line), styles["Bodyx"]))
    flush_table(table_rows, story)


def header_footer(canvas, doc):
    canvas.saveState()
    width, height = landscape(A4)
    canvas.setFont(FONT, 7)
    canvas.setFillColor(colors.HexColor("#526577"))
    canvas.drawString(14 * mm, height - 9 * mm, "SCHLENKER 36/10 – REV13.8 RUN OUT – OFFLINE ENGINEERING EVIDENCE")
    canvas.drawRightString(width - 14 * mm, 9 * mm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#1C5D8F"))
    canvas.line(14 * mm, height - 11 * mm, width - 14 * mm, height - 11 * mm)
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUTPUT),
    pagesize=landscape(A4),
    leftMargin=14 * mm,
    rightMargin=14 * mm,
    topMargin=16 * mm,
    bottomMargin=14 * mm,
    title="SCHLENKER REV13.8 Final Engineering Verification Report",
    author="FBS Automation / Codex engineering evidence",
)
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="evidence", frames=[frame], onPage=header_footer)])

story = []
for index, source in enumerate(SOURCES):
    add_markdown(source, story, first=index == 0)
doc.build(story)
print(OUTPUT)

