"""Thử nhanh bằng trình duyệt trên bản đang chạy. Không in mật khẩu, cookie hay nội dung trả về."""
import time
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from deployment.presentation.present import HOME, ROLES, get

BASE="https://localhost:18451"
def main():
    out=[]
    timings=[]
    baseline=json.loads((Path(__file__).resolve().parents[2]/"docs/presentation/QA.json").read_text("utf8"))["browser_checks"]
    expected={(r[0],r[2]):(r[3],r[4]) for r in baseline}
    users=get("accounts.json")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(Path(os.environ["ProgramFiles"])/"Google/Chrome/Application/chrome.exe"),
            args=["--ignore-certificate-errors-spki-list="+get("pin.json")])
        for role in ROLES:
            mobile=role in ("thanhvien_daban","ungvien_guest")
            context=browser.new_context(viewport={"width":390 if mobile else 1366,"height":844 if mobile else 900})
            # Không gọi tới dịch vụ thanh toán, AI, theo dõi hay CDN công cộng.
            context.route("**/*",lambda r: r.continue_() if urlsplit(r.request.url).hostname=="localhost" else r.abort())
            page=context.new_page()
            page.goto(BASE+"/taikhoan/dangnhap/?next=/demo/")
            page.locator('input[name="username"]').fill(role)
            page.locator('input[name="password"]').fill(users[role])
            page.locator('form button:not([type]),button[type="submit"],input[type="submit"]').first.click()
            page.wait_for_url(BASE+"/demo/")
            assert role in page.locator("body").inner_text()
            cookies=context.cookies()
            assert any(c["name"]=="kmgpresent_session" and c["secure"] and c["httpOnly"] for c in cookies)
            if role in ("chunhiem","thanhvien_daban"):
                page.screenshot(path=str(HOME/("menu-"+role+".png")))
            for path in ["/tong-quan/","/workspace/","/sukien/","/ve/cua-toi/","/workspace/dao-tao/","/workspace/tin-nhan/","/tuyen-thanh-vien/","/workspace/tai-chinh/","/workspace/quan-tri/","/workspace/giam-sat/","/demo/knowledge/?q=KMG","/workspace/cong-viec/","/thongbao/","/taikhoan/trang-thai/"]:
                started=time.perf_counter()
                resp=page.goto(BASE+path,wait_until="domcontentloaded")
                status=resp.status
                assert status in (200,403),(role,path,status)
                final=urlsplit(page.url).path
                timings.append([role,path,round((time.perf_counter()-started)*1000,2)])
                if (role,path) in expected:assert (status,final)==expected[role,path],(role,path,status,final)
                if path=="/workspace/quan-tri/":
                    if role=="chunhiem":assert status==200 and final==path
                    if role=="thanhvien_daban":assert status==403 or final!=path
                if path.startswith("/demo/knowledge"):
                    assert status==200 and "Tra cứu" in page.locator("h1").inner_text()
                    if role=="thanhvien_daban":
                        assert page.locator("section").inner_text().strip().startswith("- [")
                overflow=page.evaluate("document.documentElement.scrollWidth-innerWidth")
                out.append([role,"mobile viewport" if mobile else "desktop",path,status,final,overflow])
            assert page.evaluate("async () => (await fetch('/workspace/', {method: 'POST'})).status")==405
            assert page.evaluate("async () => (await fetch('/ve/thanhtoan/webhook/sepay/', {method: 'POST'})).status")==403
            csrf=next(c["value"] for c in context.cookies() if c["name"]=="kmgpresent_csrf")
            logout=page.evaluate("""async (token) => {

              const resp=await fetch('/taikhoan/dangxuat/',{method:'POST',headers:{'X-CSRFToken':token},body:new URLSearchParams()});
              return resp.status;
            }""",csrf)
            assert logout<500 and not any(c["name"]=="kmgpresent_session" and c["value"] for c in context.cookies())
            context.close()
        browser.close()
    (HOME/"timings736.json").write_text(json.dumps(timings),encoding="utf8")
    (HOME/"browser-evidence.json").write_text(json.dumps(out,ensure_ascii=False),encoding="utf8")
    print("Browser checks:",len(out),"roles:",len(users))
if __name__=="__main__":main()
