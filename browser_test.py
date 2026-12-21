from playwright.sync_api import sync_playwright, expect
import os
from pathlib import Path
with sync_playwright() as api:
    b=api.chromium.launch(channel="msedge",headless=True)
    page=b.new_page(viewport={"width":1500,"height":1000})
    page.set_default_timeout(60000)
    page.goto(os.getenv("NEXTGEN_URL","http://127.0.0.1:8512"))
    def nav(label):
        page.locator('[data-testid="stSidebar"] label').filter(has_text=label).first.click()
        if label!="Overview":
            page.get_by_role("heading",name=label,exact=True).wait_for()
    def click(name):
        page.get_by_role("button",name=name).first.click()
    def shot(name):
        page.wait_for_timeout(1300)
        assert not page.locator('[data-testid="stException"],[data-testid="stAlertContentError"]').count()
        page.screenshot(path=f"screenshots/{name}.png")
    nav("Upload Dataset")
    page.locator('input[type=file]').first.set_input_files("sample_data/demo_commerce.csv")
    click("Import dataset")
    page.get_by_text("Dataset validated and imported.").wait_for()
    nav("Overview")
    page.get_by_text("Potential outcomes",exact=True).wait_for()
    shot("overview")
    nav("AI Agent Studio")
    click("Run investigation")
    page.locator('[data-testid="stJson"]').first.wait_for()
    shot("agents")
    nav("Knowledge Base")
    page.get_by_label("Search documents and remarks").fill("delivery delay")
    page.get_by_label("Search documents and remarks").press("Enter")
    page.get_by_text("remarks · index",exact=False).first.wait_for()
    shot("retrieval")
    page.reload()
    page.get_by_text("Potential outcomes",exact=True).wait_for()
    print("Browser upload, dashboard, investigation, search and refresh passed")
    b.close()
