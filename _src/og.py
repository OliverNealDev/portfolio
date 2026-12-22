"""Make og/*.jpg, the 1200 x 630 pictures shown when a page is shared.

    python _src/og.py

Needs Playwright and Microsoft Edge. Uses the same boards and pictures as the site.
"""
import functools, http.server, io, pathlib, threading
from PIL import Image
from playwright.sync_api import sync_playwright
import build

ROOT = pathlib.Path(__file__).resolve().parent.parent
CARDS = {  # file: (headline, line under it, board or picture)
    "home": ("Oliver Neal", "Unity and C# programmer, leading the tech at Shiverbug Studios", "board:cyber-station"),
    "out-of-water": ("Out of Water", "My part of it", "out-of-water/surf"),
    "cyber-station": ("Cyber Station", "How it works", "board:cyber-station"),
    "minimalists": ("Minimalists", "How it works", "board:minimalists"),
    "wanted": ("Wanted", "How it works", "board:wanted"),
    "unicellular": ("Unicellular", "How it works", "board:unicellular"),
    "tile-turfer": ("Tile Turfer", "How it works", "board:tile-turfer"),
    "tank-game": ("3D Netcode Tank Game", "How it works", "tank-game/driving"),
    "pinnable": ("Pinnable", "How it works", "pinnable/play"),
    "space-bar": ("Space Bar Simulator", "My part of it", "space-bar/diner"),
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
site = f"http://127.0.0.1:{server.server_port}/"


def biggest(name):
    found, _ = build.sizes_of(name)
    return f"media/{name}-{max(found)}.avif"


def card(title, line, art):
    if art.startswith("board:"):
        slug = art[6:]
        head = build.GAMES[slug]["head"]
        pic = f'<div class="board" style="--w:1010px;--head:{head};position:absolute;right:-230px;top:calc(64px - 1010px * {head})"><img src="{biggest("boards/" + slug)}" alt=""></div>'
        width = 430
    else:
        pic = f'<img src="{biggest(art)}" alt="" style="position:absolute;right:0;top:0;width:680px;height:630px;object-fit:cover;max-width:none">'
        width = 440
    by = "" if title == "Oliver Neal" else "<b>Oliver Neal</b>"
    return f'''<!doctype html><html lang="en"><head><base href="{site}"><link rel="stylesheet" href="site.css"><style>
html{{font-size:16px}} body{{width:1200px;height:630px;overflow:hidden;position:relative;background:#fff}}
.w{{position:absolute;left:52px;top:46px;bottom:46px;width:{width}px;display:flex;flex-direction:column;z-index:2}}
.w h1{{font-size:78px;line-height:.98;letter-spacing:-.03em;text-wrap:balance}} .w p{{font-size:28px;line-height:1.28;color:#4c4c50;margin-top:18px}} .w b{{font-weight:500;font-size:28px;margin-top:auto}}
</style></head><body>{pic}<div class="w"><h1>{title}</h1><p>{line}</p>{by}</div></body></html>'''


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True, args=["--disable-gpu"])
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.goto(site + "404.html")
    for name, (title, line, art) in CARDS.items():
        page.set_content(card(title, line, art), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(150)
        Image.open(io.BytesIO(page.screenshot())).convert("RGB").save(ROOT / "og" / f"{name}.jpg", quality=88, optimize=True, progressive=True)
        print("og", name)
    browser.close()
server.shutdown()
