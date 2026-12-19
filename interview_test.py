"""Exercise the complete synthetic walkthrough in a fresh browser and vault."""
import secrets,tempfile,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).parent/"tests"))
from test_restart import server

def run(url):
    Path("screenshots").mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel="msedge",headless=True)
        p=b.new_page(viewport={"width":1440,"height":1050})
        p.set_default_timeout(60000)
        p.on("pageerror",lambda error:print("Client error",error))
        def click(label):
            p.get_by_role("button",name=label,exact=True).first.click()
            p.locator("[role=status]").first.wait_for(state="hidden",timeout=180000)
            if p.locator("[role=alert]").count():raise AssertionError(p.locator("[role=alert]").all_text_contents())
        def shot(label):
            p.wait_for_timeout(300)
            p.screenshot(path="screenshots/v31_"+label+".png")
        try:
            p.goto(url)
            p.get_by_text("Create account").click()
            name="demo"+secrets.token_hex(5)
            password=secrets.token_urlsafe(20)
            p.locator("input[name=name]").fill(name)
            p.locator("input[name=password]").fill(password)
            p.get_by_label("Full name").fill("Demo Operator")
            p.get_by_label("Email address").fill(name+"@example.com")
            p.get_by_label("Confirm password").fill(password)
            p.get_by_role("button",name="Register and sign in",exact=True).click()
            p.locator("select[name=sample]").wait_for()
            click("Start Demo")
            p.get_by_text("Healthcare revenue cycle",exact=True).wait_for()
            shot("start")
            for label in ["Clean preview","Extract keywords","Approve training","Activate winner","Index procedure","Run supervisor","Approve and rank","Explain decision"]:
                click(label)
                print(label,flush=True)
            click("Inspect recommendation")
            p.locator("#dossier").wait_for()
            shot("decision")
            p.locator("#dossier h3").filter(has_text="Waterfall").scroll_into_view_if_needed()
            shot("shap")
            p.locator("select[name=review]").select_option("Approve")
            click("Save human review")
            click("Evaluate and report")
            p.get_by_text("Walkthrough complete").wait_for()
            shot("evaluation")
            with p.expect_download() as event:click("QA PDF")
            assert event.value.path().read_bytes().startswith(b"%PDF")
            p.locator('aside button[title="Agents"]').click()
            p.locator('input[name="question"]').fill("Explain this recommendation")
            click("Run analysis")
            p.get_by_text("Token count unavailable",exact=False).first.wait_for()
            shot("supervisor")
            p.set_viewport_size({"width":390,"height":844})
            click("Resume guided demo")
            p.evaluate("window.scrollTo(0,0)")
            assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            shot("mobile")
            print("Guided workflow, evidence, report, supervisor and mobile checks passed")
        except Exception:
            print(p.locator("body").inner_text()[-900:])
            raise
        finally:b.close()

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as root:
        with server(root) as url:run(url)
