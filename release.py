"""Build an allowlisted source release. Never include local state or environments."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from src.printing import pdf
from pypdf import PdfReader
import hashlib

chapters="README DEPLOYMENT_STATUS INGESTION PERFORMANCE_32 FIVE_MINUTE_DEMO ARCHITECTURE_31 PROVIDER EVALUATION PERFORMANCE USER_GUIDE PROJECT_AUDIT ARCHITECTURE DATA_PIPELINE ML_PIPELINE NLP_PIPELINE RAG_PIPELINE AGENT_ARCHITECTURE NBA_ENGINE MODEL_EVALUATION SECURITY API_DOCUMENTATION DEPLOYMENT_GUIDE TEST_REPORT INTERVIEW_GUIDE".split()
chapters.extend(["FEATURE_MATRIX","SOURCE_AUDIT","IMPLEMENTATION_AUDIT_32","TEST_EXECUTION_REPORT_32"])
from diagrams31 import build as architecture
architecture()
from handbook import build
build(chapters)
book=Path("docs/NEXTGEN_Handbook_3.2.pdf")
reader=PdfReader(book)
assert len(reader.pages)>10
print("Handbook pages",len(reader.pages))
files=[Path(n) for n in "verify_hosted.py verify_optional.py render.yaml TEST_CASES_31.csv web/Guide.tsx web/guide.css web/Auth.tsx web/auth.css web/Tables.tsx web/tables.css diagrams31.py scale31.py benchmark32.py browser32.py auth_browser.py interview_test.py evaluate_agents.py evaluation/corpus.tsv evaluation/gold.tsv evidence/agents.json evidence/optional.json evidence/retrieval.json evidence/performance.csv docs/ARCHITECTURE_31.pdf app.py api.py handbook.py download_model.py web/Studio.tsx web/studio.css samples/randomized.csv config.py demo.py verify_demo.py browser_test.py web_test.py release.py run.bat Dockerfile docker-compose.yml .gitignore .dockerignore .env.example .streamlit/config.toml .github/workflows/tests.yml web/index.html web/package-lock.json web/package.json web/main.tsx web/style.css".split()]
files.extend(Path("README.md") if n=="README" else Path("docs")/(n+".md") for n in chapters)
files.append(book)
for glob in ["requirements*.txt","*.ps1","tests/*.py","src/*.py","ui/*.py","screenshots/v31_*.png","web/dist/**/*"]:
    files.extend(p for p in Path(".").glob(glob) if p.is_file())
for name in "A_classification.csv B_regression.csv C_text.csv D_history.csv E_mixed.csv F_no_target.csv G_unseen.csv H_small.csv I_single.csv J_workbook.xlsx K_legacy.xls".split():
    files.append(Path("samples")/name)
from demo import DOMAINS
files.extend(Path("samples")/f"demo_{domain}.csv" for domain in DOMAINS)
archive=Path("NEXTGEN_AI_3.2.zip")
with ZipFile(archive,"w",ZIP_DEFLATED) as z:
    for path in sorted(files):
        z.write(path,path.as_posix())
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(z.read(n)==Path(n).read_bytes() for n in z.namelist())
    assert all(not set(Path(n).parts).intersection({".env","storage",".nextgen",".venv","node_modules",".extra",".runtime"}) and not n.endswith((".key",".sqlite",".db",".log",".joblib",".pyc")) for n in z.namelist())
    assert "web/dist/index.html" in z.namelist()
    print("Files",len(z.namelist()),"Bytes",archive.stat().st_size,"SHA256",hashlib.sha256(archive.read_bytes()).hexdigest())
