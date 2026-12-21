"""Build the single authoritative NEXTGEN AI engineering handbook."""
from html import escape
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    Flowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Line, Rect, String


SOURCES = [
    ("Project overview", Path("README.md")),
    ("Architecture", Path("docs/ARCHITECTURE.md")),
    ("Data pipeline", Path("docs/DATA_PIPELINE.md")),
    ("Ingestion", Path("docs/INGESTION.md")),
    ("NLP pipeline", Path("docs/NLP_PIPELINE.md")),
    ("RAG pipeline", Path("docs/RAG_PIPELINE.md")),
    ("ML pipeline", Path("docs/ML_PIPELINE.md")),
    ("Model evaluation", Path("docs/MODEL_EVALUATION.md")),
    ("Retrieval and agent evaluation", Path("docs/EVALUATION.md")),
    ("Next Best Action engine", Path("docs/NBA_ENGINE.md")),
    ("API documentation", Path("docs/API_DOCUMENTATION.md")),
    ("Security", Path("docs/SECURITY.md")),
    ("Deployment guide", Path("docs/DEPLOYMENT_GUIDE.md")),
    ("Deployment status", Path("docs/DEPLOYMENT_STATUS.md")),
    ("User guide", Path("docs/USER_GUIDE.md")),
    ("Five-minute demonstration", Path("docs/FIVE_MINUTE_DEMO.md")),
    ("Performance", Path("docs/PERFORMANCE.md")),
    ("Testing and validation", Path("docs/TEST_REPORT.md")),
    ("Project audit", Path("docs/PROJECT_AUDIT.md")),
    ("Feature completion matrix", Path("docs/FEATURE_MATRIX.md")),
    ("Provider configuration", Path("docs/PROVIDER.md")),
    ("Interview guide", Path("docs/INTERVIEW_GUIDE.md")),
]


def clean_text(value):
    value = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", value)
    value = value.replace("`", "")
    return escape(value)


class HandbookDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        if flowable.style.name not in {"HandbookChapter", "HandbookSection"}:
            return
        level = 0 if flowable.style.name == "HandbookChapter" else 1
        text = flowable.getPlainText()
        key = f"toc-{self.page}-{len(text)}-{level}"
        self.canv.bookmarkPage(key)
        self.notify("TOCEntry", (level, text, self.page))


def flow(labels):
    drawing = Drawing(485, 64)
    for i, label in enumerate(labels):
        x = i * 123
        if i:
            drawing.add(Line(x - 16, 32, x, 32, strokeColor=colors.HexColor("#6656ca")))
        drawing.add(Rect(x, 8, 108, 48, rx=6, ry=6, fillColor=colors.HexColor("#eaeafb"), strokeWidth=0))
        drawing.add(String(x + 54, 29, label, fontName="Helvetica-Bold", fontSize=9,
                          textAnchor="middle", fillColor=colors.HexColor("#36317a")))
    return drawing


def build():
    Path("docs").mkdir(exist_ok=True)
    font = "Helvetica"
    if Path("C:/Windows/Fonts/arial.ttf").exists():
        pdfmetrics.registerFont(TTFont("LocalSans", "C:/Windows/Fonts/arial.ttf"))
        font = "LocalSans"
    styles = getSampleStyleSheet()
    cover = ParagraphStyle("Cover", parent=styles["Title"], fontName=font, fontSize=28,
                           leading=34, textColor=colors.HexColor("#192950"), spaceAfter=14)
    subtitle = ParagraphStyle("Subtitle", parent=styles["Heading2"], fontName=font,
                              fontSize=15, leading=20, textColor=colors.HexColor("#5743bb"), spaceAfter=10)
    chapter = ParagraphStyle("HandbookChapter", parent=styles["Heading1"], fontName=font,
                             fontSize=21, leading=25, textColor=colors.HexColor("#192950"), spaceAfter=14)
    section = ParagraphStyle("HandbookSection", parent=styles["Heading2"], fontName=font,
                             fontSize=13, leading=17, textColor=colors.HexColor("#5743bb"), spaceBefore=8, spaceAfter=6)
    subsection = ParagraphStyle("HandbookSubsection", parent=styles["Heading3"], fontName=font,
                                fontSize=11, leading=14, textColor=colors.HexColor("#253553"), spaceBefore=6, spaceAfter=4)
    body = ParagraphStyle("HandbookBody", parent=styles["BodyText"], fontName=font,
                          fontSize=9.5, leading=12.5, spaceAfter=5, textColor=colors.HexColor("#253553"))
    toc_style = ParagraphStyle("TOC", fontName=font, fontSize=10, leading=14,
                               leftIndent=20, firstLineIndent=-10, textColor=colors.HexColor("#253553"))
    toc = TableOfContents()
    toc.levelStyles = [toc_style, ParagraphStyle("TOCSection", parent=toc_style, leftIndent=36, firstLineIndent=-10, fontSize=9)]

    def header(canvas, document):
        canvas.saveState()
        canvas.setFillColorRGB(.1, .15, .3)
        canvas.rect(0, 788, 600, 54, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.setFillColorRGB(1, 1, 1)
        canvas.drawString(48, 811, "NEXTGEN AI   /   3.2.1")
        canvas.drawRightString(545, 811, "ENGINEERING HANDBOOK")
        canvas.setFillColorRGB(.25, .3, .5)
        canvas.drawString(48, 30, "From Data to Intelligent Decisions")
        canvas.drawRightString(545, 30, str(document.page))
        canvas.restoreState()

    story = [
        Spacer(1, 80),
        Paragraph("NEXTGEN AI 3.2.1", cover),
        Paragraph("Production Engineering Handbook", subtitle),
        Paragraph("A verified hybrid AI decision-intelligence workbench for dataset discovery, prediction, evidence retrieval, bounded agents and human-reviewed next best actions.", body),
        Spacer(1, 18),
        Paragraph("Source of truth", subtitle),
        Paragraph("This handbook is generated from the current README, source documentation, test report, performance evidence and deployment status. It excludes credentials, local databases, model caches and historical duplicate handbooks.", body),
        PageBreak(),
        Paragraph("Table of contents", subtitle),
        toc,
        PageBreak(),
    ]

    for title, source in SOURCES:
        if not source.exists():
            raise FileNotFoundError(source)
        story.append(Paragraph(clean_text(title), chapter))
        if title == "Architecture":
            story.append(flow(["React client", "Session check", "Domain tools", "Signed vault"]))
            story.append(Spacer(1, 8))
        lines = source.read_text(encoding="utf8").splitlines()
        for index, line in enumerate(lines):
            if not line.strip() or line.startswith("```"):
                continue
            if title == "Project overview" and index == 0 and line.startswith("# "):
                continue
            if line.startswith("# "):
                continue
            if line.startswith("## "):
                story.append(Paragraph(clean_text(line[3:]), section))
            elif line.startswith("### "):
                story.append(Paragraph(clean_text(line[4:]), subsection))
            else:
                story.append(Paragraph(clean_text(line), body))

    output = Path("docs/NEXTGEN_Handbook.pdf")
    HandbookDocTemplate(str(output), pagesize=A4, leftMargin=50, rightMargin=50,
                        topMargin=80, bottomMargin=55, title="NEXTGEN AI 3.2.1").multiBuild(
                            story, onFirstPage=header, onLaterPages=header)
    return output


if __name__ == "__main__":
    print(build())
