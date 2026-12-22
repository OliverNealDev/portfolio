"""Print cv.html to Oliver_Neal_CV.pdf.

    python _src/cv_pdf.py [out.pdf]

Needs Playwright and Microsoft Edge. The page uses one variable font; a PDF made from that has text
no application system can read, so the print swaps in four plain weights of the same typeface.
"""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "Oliver_Neal_CV.pdf")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
site = f"http://127.0.0.1:{server.server_port}"

faces = "".join(
    f'@font-face{{font-family:"Special Gothic CV";font-weight:{w};src:url("/_src/cv-fonts/special-gothic-{w}.ttf")}}'
    for w in (400, 500, 600, 700)
)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True, args=["--disable-gpu"])
    page = browser.new_page()
    page.route("**/gc.zgo.at/**", lambda route: route.abort())
    page.goto(site + "/cv.html", wait_until="load")
    page.add_style_tag(content=faces + 'html,body,h1,h2,h3{font-family:"Special Gothic CV" !important}')
    page.evaluate(
        "Promise.all([400,500,600,700].map(w => document.fonts.load(w + ' 16px \"Special Gothic CV\"')))"
    )
    page.pdf(path=str(OUT), prefer_css_page_size=True, print_background=True, tagged=True)
    browser.close()
server.shutdown()
print("wrote", OUT)
