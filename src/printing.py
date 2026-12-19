from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
import textwrap

def pdf(title,body):
    buffer=BytesIO()
    doc=Canvas(buffer,pagesize=A4)
    doc.setTitle(title)
    y=0
    for line in body.splitlines():
        heading=line.startswith("#")
        if heading and y<125:
            y=0
        for part in textwrap.wrap(line.lstrip("# "),65 if heading else 95) or [""]:
            if y<56:
                if doc.getPageNumber()>1 or y!=0 or doc._code:
                    doc.showPage()
                doc.setFillColorRGB(.09,.16,.34)
                doc.rect(0,770,596,72,fill=1,stroke=0)
                doc.setFillColorRGB(1,1,1)
                doc.setFont("Helvetica-Bold",13)
                doc.drawString(40,800,"NEXTGEN AI 3.2   /   "+title)
                doc.setFont("Helvetica",9)
                doc.drawRightString(550,800,str(doc.getPageNumber()))
                y=742
            doc.setFillColorRGB(.31,.23,.75) if heading else doc.setFillColorRGB(.11,.18,.31)
            doc.setFont("Helvetica-Bold" if heading else "Helvetica",13 if heading else 10)
            doc.drawString(40,y,part)
            y-=22 if heading else 14
    doc.save()
    return buffer.getvalue()
