from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.colors import HexColor
from textwrap import wrap
from pathlib import Path

def build():
    Path("docs").mkdir(exist_ok=True)
    c=Canvas("docs/ARCHITECTURE_31.pdf",pagesize=landscape(A4))
    c.setTitle("NEXTGEN AI 3.1 | Architecture")
    navy="#182747"
    violet="#5946cf"
    def label(x,y,t,size=11,bold=False,color=navy):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
        c.drawString(x,y,t)
    def page(number,title,subtitle,rows,foot):
        c.setFillColor(HexColor("#f5f7fc"))
        c.rect(0,0,842,596,fill=1,stroke=0)
        label(44,550,"NEXTGEN AI 3.1   /   ARCHITECTURE                                     0"+str(number),11,True,violet)
        label(44,506,title,25,True)
        label(44,480,subtitle,12)
        for row,(lane,nodes) in enumerate(rows):
            y=384-row*132
            label(44,y+40,lane.upper(),10,True,violet)
            for j,(name,text) in enumerate(nodes):
                x=44+191*j
                c.setFillColor(HexColor("#ffffff"))
                c.setStrokeColor(HexColor("#d9dff0"))
                c.roundRect(x,y-54,168,80,8,fill=1,stroke=1)
                label(x+10,y+4,name,12,True)
                for k,line in enumerate(wrap(text,30)):
                    label(x+10,y-14-12*k,line,9.2)
                if j<3:
                    c.setStrokeColor(HexColor(violet))
                    c.line(x+168,y-12,x+190,y-12)
                    c.line(x+185,y-16,x+190,y-12)
                    c.line(x+185,y-8,x+190,y-12)
        label(44,30,foot,10)
        c.showPage()
    page(1,"Application and data boundaries","All interactive project operations use the account-scoped FastAPI service.",[
    ("Client request",[("React / Vite","Port 8020, same origin"),("FastAPI","Validate request and origin"),("Session and roles","Cookie digest and expiry"),("Owner vault","Principal selects directory")]),
    ("Revision write",[("Input","Validated tables, documents or review"),("Domain tools","Profile, train, explain, retrieve"),("Snapshot","Compress and sign local state"),("SQLite","Return new revision ID to client")]),
    ("Optional services",[("Explicit consent","Local tools are the default"),("Gemini REST","Only approved evidence"),("Call validator","Check function and arguments"),("Trace","Record usage and source references")])],
    "Streamlit on port 8520 is a separate local fallback with no account authorization. Never publish it to untrusted users.")
    page(2,"Training, inference and human review","Selection uses inner validation. Test rows remain outside the search.",[
    ("Training",[("Original data","Observed rows and approved predictors"),("Inner folds","Fit preprocessing per fold"),("Optuna and AutoML","Compare macro F1 or MAE"),("Candidate","Refit and evaluate holdout")]),
    ("Inference",[("Operator activation","Commit approved model"),("Pending records","Apply the fitted pipeline"),("Forecast","Keep probabilities separate"),("Evidence","Training neighbors and SHAP")]),
    ("Decision",[("Authorized options","Check label, field, budget"),("Ranking","Order and historical rates or scenario value"),("Dossier","Show alternatives, policy and uncertainty"),("Human review","Save decision separately from prediction")])],
    "The simulator changes inputs without altering the original. Association and scenario utility do not establish treatment effects.")
    page(3,"Retrieval, supervision and evaluation","Each lane describes a separate execution path with its own evidence.",[
    ("Retrieval",[("Documents and text","Parse and version passages"),("Indexes","BM25, TF-IDF, optional MiniLM"),("Rank fusion","Filter sources and combine ranks"),("Citations","Show original passages and IDs")]),
    ("Supervisor",[("Mission","Check available state"),("Route","Read-only function choices"),("Execute","Run tool and retain evidence"),("Finish","Validate references or use local recovery")]),
    ("Evaluation",[("Frozen corpus","Index 36 passages only"),("108 queries","Score four rankers"),("Judgments","Compare to separate gold IDs"),("Reports","Record timings and errors")])],
    "No provider can authorize training or an intervention. Hosted model behavior requires a separate live evaluation.")
    c.save()

if __name__=="__main__":build()
