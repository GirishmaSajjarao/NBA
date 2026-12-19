import secrets,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

def check(url):
    name="auth"+secrets.token_hex(6)
    password=secrets.token_urlsafe(22)
    email=name+"@example.com"
    expect.set_options(timeout=65000)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="msedge",headless=True)
        p=browser.new_page(viewport={"width":1366,"height":900})
        p.set_default_timeout(65000)
        def click(label):p.get_by_role("button",name=label,exact=True).click()
        def fill(label,value):p.get_by_label(label,exact=True).fill(value)
        p.goto(url,timeout=150000)
        click("Create account")
        p.screenshot(path="storage/auth-desktop.png",full_page=True)
        p.set_viewport_size({"width":390,"height":844})
        p.screenshot(path="storage/auth-mobile.png",full_page=True)
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        fill("Full name","Demo Analyst")
        fill("Username",name)
        fill("Email address","invalid")
        fill("Password",password)
        click("Show password")
        assert p.locator("#password").get_attribute("type")=="text"
        click("Hide password")
        fill("Confirm password","different")
        click("Register and sign in")
        expect(p.get_by_text("Passwords do not match.")).to_be_visible()
        expect(p.get_by_text("Enter a valid email address.")).to_be_visible()
        fill("Email address",email.upper())
        fill("Confirm password",password)
        click("Register and sign in")
        expect(p.get_by_text("Account created.",exact=False)).to_be_visible()
        expect(p.get_by_text("Email unverified",exact=False)).to_be_visible()
        p.locator("select[name=sample]").wait_for()
        print("Mobile registration and validation passed",flush=True)
        for identifier in (email,name.upper()):
            click("Sign out")
            fill("Username or email",identifier)
            fill("Password",password)
            click("Sign in")
            p.locator("select[name=sample]").wait_for()
            p.reload()
            p.locator("select[name=sample]").wait_for()
            p.set_viewport_size({"width":1366,"height":900})
            print("Email" if "@" in identifier else "Username","login and refresh passed",flush=True)
        click("Sign out")
        expect(p.get_by_role("button",name="Sign in",exact=True)).to_be_visible()
        browser.close()

def safe_check(url):
    try:
        check(url)
    except Exception as exc:
        # Avoid Playwright assertion snapshots containing form data.
        raise RuntimeError("Browser verification failed: "+type(exc).__name__) from None

if __name__=="__main__":
    if len(sys.argv)>1:safe_check(sys.argv[1])
    else:
        sys.path.insert(0,str(Path(__file__).parent/"tests"))
        from test_restart import server
        with tempfile.TemporaryDirectory() as tmp,server(tmp) as url:safe_check(url)
