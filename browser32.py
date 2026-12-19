"""Desktop and mobile smoke check, synthetic CSV only."""
from pathlib import Path
import secrets,sys,tempfile
from playwright.sync_api import sync_playwright
from benchmark32 import generate

def check(url):
    with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
        path=Path(temp)/"synthetic.csv"
        generate(path,50000)
        b=pw.chromium.launch(channel="msedge",headless=True)
        p=b.new_page(viewport={"width":1440,"height":960})
        p.set_default_timeout(150000)
        def click(label):p.get_by_role("button",name=label,exact=True).first.click()
        p.goto(url)
        click("Create account")
        user="upload"+secrets.token_hex(6)
        pwd=secrets.token_urlsafe(24)
        for key,value in dict(name=user,full_name="Demo Analyst",email=user+"@example.com",password=pwd,confirm_password=pwd).items():
            p.locator("input[name="+key+"]").fill(value)
        click("Register and sign in")
        p.locator('input[name="file"]').first.set_input_files(path)
        p.locator('input[name="analysis"]').fill("1000")
        click("Import dataset")
        p.get_by_text("50,000 source rows",exact=False).first.wait_for()
        p.locator('aside button[title="Datasets"]').click()
        click("Browse source")
        p.get_by_text("Source row",exact=True).first.wait_for()
        p.locator(".tableTool").last.scroll_into_view_if_needed()
        Path("storage").mkdir(exist_ok=True)
        p.screenshot(path="storage/table-desktop.png")
        p.set_viewport_size({"width":390,"height":844})
        p.locator(".tableTool").first.scroll_into_view_if_needed()
        p.screenshot(path="storage/table-mobile.png")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("Desktop and mobile, 50000 rows, paginated preview passed")
        b.close()

if __name__=="__main__":
    if len(sys.argv)>1:check(sys.argv[1])
    else:
        sys.path.insert(0,str(Path(__file__).parent/"tests"))
        from test_restart import server
        with tempfile.TemporaryDirectory() as root,server(root) as url:check(url)
