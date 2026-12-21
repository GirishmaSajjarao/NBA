"""Render documentation, flow diagrams, and browser captures from this release."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Image,KeepTogether
from reportlab.graphics.shapes import Drawing,Rect,String,Line
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def build(chapters):
    font="Helvetica"
    if Path("C:/Windows/Fonts/arial.ttf").exists():
        pdfmetrics.registerFont(TTFont("LocalSans","C:/Windows/Fonts/arial.ttf"))
        font="LocalSans"
    styles=getSampleStyleSheet()
    body=ParagraphStyle("body",fontName=font,fontSize=10,leading=13.5,spaceAfter=6,textColor=colors.HexColor("#253553"))
    title=ParagraphStyle("chapter",parent=styles["Heading1"],fontSize=22,leading=26,spaceAfter=16,textColor=colors.HexColor("#192950"))
    sub=ParagraphStyle("subtitle",parent=styles["Heading2"],fontSize=13,leading=17,textColor=colors.HexColor("#5743bb"))
    def header(c,d):
        c.setFillColorRGB(.1,.15,.3)
        c.rect(0,788,600,54,fill=1,stroke=0)
        c.setFont("Helvetica-Bold",11)
        c.setFillColorRGB(1,1,1)
        c.drawString(48,811,"NEXTGEN AI   /   3.2")
        c.drawRightString(545,811,"ENGINEERING HANDBOOK")
        c.setFillColorRGB(.25,.3,.5)
        c.drawString(48,30,"From Data to Intelligent Decisions")
        c.drawRightString(545,30,str(d.page))
    def flow(labels):
        d=Drawing(485,64)
        for i,t in enumerate(labels):
            x=i*123
            if i:d.add(Line(x-16,32,x,32,strokeColor=colors.HexColor("#6656ca")))
            d.add(Rect(x,8,108,48,rx=6,ry=6,fillColor=colors.HexColor("#eaeafb"),strokeWidth=0))
            d.add(String(x+54,29,t,fontName="Helvetica-Bold",fontSize=9,textAnchor="middle",fillColor=colors.HexColor("#36317a")))
        return d
    story=[]
    diagrams={"ARCHITECTURE_31":["Start demo","Stage gate","Execute tool","Checkpoint"],"PROVIDER":["Consent","Gemini call","Validate tool","Cite facts"],"EVALUATION":["Gold queries","Rank corpus","Check source","Score results"],"ARCHITECTURE":["React client","Session check","Domain tools","Signed vault"],"ML_PIPELINE":["Observed rows","Inner validation","Holdout test","Approval"],"RAG_PIPELINE":["Passages","BM25 + vectors","Rank fusion","Cited extracts"],"NBA_ENGINE":["Forecast","Eligibility","Rank + evidence","Human review"]}
    for chapter in chapters:
        if chapter in ("SOURCE_AUDIT","FEATURE_MATRIX"):continue
        if story:story.append(PageBreak())
        source=Path("README.md") if chapter=="README" else Path("docs")/(chapter+".md")
        content=source.read_text(encoding="utf8")
        if chapter=="TEST_REPORT":content=content.split("## Earlier local release")[0]
        for line in content.splitlines():
            if not line.strip() or line.startswith("```"):continue
            style=title if line.startswith("# ") else sub if line.startswith("##") else body
            story.append(Paragraph(escape(line.lstrip("# ").replace("`","")),style))
            if style==title and chapter in diagrams:story.append(flow(diagrams[chapter]))
    for path in sorted(Path("screenshots").glob("v31_*.png")):
        photo=Image(str(path))
        ratio=min(485/photo.imageWidth,620/photo.imageHeight)
        photo.drawWidth=photo.imageWidth*ratio
        photo.drawHeight=photo.imageHeight*ratio
        story.extend([PageBreak(),Paragraph("Browser capture / "+path.stem[4:].title(),title),photo])
    Path("docs").mkdir(exist_ok=True)
    SimpleDocTemplate("docs/NEXTGEN_Handbook_3.2.pdf",pagesize=A4,leftMargin=50,rightMargin=50,topMargin=80,bottomMargin=55,title="NEXTGEN AI 3.2").build(story,onFirstPage=header,onLaterPages=header)
