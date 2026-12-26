"""Builds the pages of oliverneal.dev.

    python _src/build.py

Reads _src/pages/*.html and _src/posts.json, and writes the finished pages next to this folder.
Also writes sitemap.xml. Needs Python 3 and Pillow (only to read the size of each picture).

A page is a few `key: value` lines, a line of three dashes, then its HTML. Inside the HTML:

    {{board minimalists}}                         a game's board: a still, and its film if there is one
    {{film cyber-station/station | alt text}}     a 16:9 film with its still
    {{pic cyber-station/ratings | alt text}}      a picture
    {{next wanted}}                               the next game, at the end of a page
    {{code Repo path/to/File.cs | what it is}}    an excerpt, up to {{end}}

Each page carries the typeface and its own share of site.css and site.js inside it, so nothing else has to arrive before it can be drawn.
"""
import base64, hashlib, html, json, os, re
from datetime import date
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = "https://oliverneal.dev/"
EMAIL = "oliverjn04@gmail.com"

# Each game's board: what is on it, and how far things on it stand up past its back edges (in board widths).
GAMES = {
    "minimalists": dict(name="Minimalists", head=0, alt="Minimalists from above: coloured buildings on a dark map, with units marching between them"),
    "wanted": dict(name="Wanted", head=0, alt="Wanted from above: a dark forest beside a road, where police with torches, a patrol car and a helicopter hunt one runaway"),
    "unicellular": dict(name="Unicellular", head=0, alt="Unicellular from above: glowing cells with little faces, drifting and fighting in the dark"),
    "tile-turfer": dict(name="Tile Turfer", head=0, alt="Tile Turfer from above: a cave whose floor is being painted blue and red"),
}
# Cyber Station opens on its film and has a board as well, a thick one: its trains are cut through, and so is the trench they run in.
ALSO = {"cyber-station": dict(head=.06, slab=.0437, alt="Cyber Station as a model: a cyan train and a magenta one cut through at the edge of the platforms, with ticket machines, kiosks, lamps and a crowd of passengers")}
# Games without a board: their name, and the film or picture that stands for them.
OTHERS = {
    "out-of-water": ("Out of Water", "out-of-water/surf"),
    "cyber-station": ("Cyber Station", "cyber-station/station"),
    "tank-game": ("3D Netcode Tank Game", "tank-game/driving"),
    "space-bar": ("Space Bar Simulator", "space-bar/diner"),
    "pinnable": ("Pinnable", "pinnable/play"),
}
# In the page's header on a wide screen, and right under the first film on a phone.
PAUSE = '<button type="button" class="pause" data-motion hidden>Pause motion</button>'
PAUSE_LOW = PAUSE.replace('"pause"', '"pause low"')


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def fresh(path):
    """A picture's address with its fingerprint on the end, so a changed or new file is never answered from an old cache."""
    with open(os.path.join(ROOT, path), "rb") as f:
        return f"{path}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"


# The typeface only has these characters in it (python _src/font.py). Emoji come from the reader's own machine.
LETTERS = {*map(chr, range(32, 127)), *"\u00a0£©°±·½×é–—‘’“”•…€−\n\t"}


def tidy_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    return re.sub(r"\s*([{};,])\s*", r"\1", css).replace(": ", ":").replace(";}", "}").strip()


def blocks(css):
    """The top-level rules in some tidied CSS, as (what comes before the brace, what's inside)."""
    at = 0
    while at < len(css):
        start = css.index("{", at)
        depth, end = 1, start + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        yield css[at:start], css[start + 1:end - 1]
        at = end


def style_for(page, css):
    """The rules a page has a use for. A rule goes only if it names a class, an id or a game that isn't on the page."""
    has = {"." + c for names in re.findall(r'class="([^"]*)"', page) for c in names.split()} | {".on", ".held"}   # the last two come from site.js
    has |= {"#" + i for i in re.findall(r'\bid="([^"]*)"', page)} | {f'"{g}"' for g in re.findall(r'data-g="([^"]*)"', page)}

    def inside(text, word):
        """Splits off every word(...) in a selector: what's left, and what was in the brackets."""
        found = []
        while (at := text.find(word + "(")) >= 0:
            depth, end = 1, at + len(word) + 1
            while depth:
                depth += {"(": 1, ")": -1}.get(text[end], 0)
                end += 1
            found.append(text[at + len(word) + 1:end - 1])
            text = text[:at] + text[end:]
        return text, found

    def used(selector):
        selector, _ = inside(selector, ":not")
        selector, choices = inside(selector, ":is")
        return (all(n in has for n in re.findall(r'[.#][A-Za-z][\w-]*|"[\w-]+"', selector))
                and all(any(used(c) for c in split(ch)) for ch in choices))

    def split(selectors):
        out, depth, last = [], 0, 0
        for i, ch in enumerate(selectors):
            depth += {"(": 1, ")": -1}.get(ch, 0)
            if ch == "," and not depth:
                out.append(selectors[last:i])
                last = i + 1
        return out + [selectors[last:]]

    def keep(css):
        out = ""
        for head, body in blocks(css):
            if re.match(r"@(media|supports)", head):
                body = keep(body)
                out += f"{head}{{{body}}}" if body else ""
            elif head.startswith("@"):
                out += f"{head}{{{body}}}"
            elif good := [x for x in split(head) if used(x)]:
                out += f"{','.join(good)}{{{body}}}"
        return out
    return keep(css)


def script_for(page, js, part=None):
    """site.js without its comments, and without the parts this page has no use for. part: only that part."""
    films = "data-film=" in page
    bits = {k: re.search(rf"/\*<{k}>\*/(.*?)/\*</{k}>\*/", js, re.S) for k in ("carry", "films")}
    if part:
        js = bits[part][1]
    else:
        js = js.replace(bits["carry"][0], "")
        js = js if films else js.replace(bits["films"][0], "")
    js = re.sub(r"^[ \t]*/\*.*?\*/[ \t]*$", "", js, flags=re.S | re.M)
    js = re.sub(r"[ \t]*/\*[^\n]*?\*/[ \t]*$", "", js, flags=re.M)
    return "\n".join(l.strip() for l in js.splitlines() if l.strip())


def sizes_of(name):
    """Every width a picture exists in: {width: height}, and the plain file for browsers without AVIF."""
    folder, stem = os.path.split(os.path.join(ROOT, "media", name))
    found, plain = {}, None
    for f in sorted(os.listdir(folder)):
        m = re.fullmatch(re.escape(stem) + r"-(\d+)\.(avif|jpg|webp|png)", f)
        if not m:
            continue
        if m[2] == "avif":
            with Image.open(os.path.join(folder, f)) as im:
                found[im.width] = im.height
        else:
            plain = f
    if not found or not plain:
        raise SystemExit(f"no picture called media/{name}")
    return dict(sorted(found.items())), plain


def films_of(name, end):
    """Every width a film exists in, for one of the three kinds of file: .av1.mp4 (small), .hevc.mp4 (for Apple's older machines) or .mp4 (plays anywhere)."""
    folder, stem = os.path.split(os.path.join(ROOT, "media", name))
    return sorted(int(m[1]) for f in os.listdir(folder) if (m := re.fullmatch(re.escape(stem) + r"-(\d+)" + re.escape(end), f)))


def picture(name, alt, sizes, first=False, cls="", capped=False):
    found, plain = sizes_of(name)
    base = f"media/{name}"
    srcset = ", ".join(f"{fresh(f'{base}-{w}.avif')} {w}w" for w in found)
    with Image.open(os.path.join(ROOT, "media", os.path.dirname(name), plain)) as im:
        w, h = im.size
    load = 'fetchpriority="high"' if first else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    cap = f' style="max-width:{max(found)}px"' if name.count("/") and not name.startswith("boards/") else ""   # never drawn larger than it is
    return (f'<picture><source type="image/avif" srcset="{srcset}" sizes="{sizes}">'
            f'<img{c} src="{fresh(os.path.dirname(base) + "/" + plain)}" alt="{html.escape(alt)}" width="{w}" height="{h}"{cap if capped else ""} {load}></picture>')


# In-between widths, only for a frame they cover completely: site.js would sooner have a sharper film than one of these stretched.
FITTED = (400, 660, 800, 1280)


def film_attrs(name):
    small, apple, plain = films_of(name, ".av1.mp4"), films_of(name, ".hevc.mp4"), films_of(name, ".mp4")
    if not small and not plain:
        return ""
    if not small or not plain:
        raise SystemExit(f"media/{name} needs both an .av1.mp4 and an .mp4")
    mark = hashlib.sha256()
    for w, end in [(w, ".av1.mp4") for w in small] + [(w, ".hevc.mp4") for w in apple] + [(w, ".mp4") for w in plain]:
        with open(os.path.join(ROOT, "media", f"{name}-{w}{end}"), "rb") as f:
            mark.update(f.read())
    with open(os.path.join(ROOT, "media", f"{name}-{small[0]}.av1.mp4"), "rb") as f:   # cut into pieces, for site.js to fetch as they're watched
        pieces = " data-pieces" if b"sidx" in f.read(4096) else ""
    ladder = lambda widths: " ".join(f"{w}+" if w in FITTED and w != max(widths) else str(w) for w in widths)
    apples = " ".join(f"{w}+" if w in apple and w in FITTED and w != max(apple) else str(w) if w in apple else f"{w}x" for w in sorted({*apple, *plain}))
    return f' data-film="media/{name}" data-v="{mark.hexdigest()[:8]}" data-av1="{ladder(small)}"{pieces}' + (f' data-hevc="{apples}"' if apple else "") + f' data-mp4="{ladder(plain)}"'


# How wide a board is drawn in each place it's used, so a browser fetches the picture that fits and no larger.
PLACES = {"hero": "(max-width: 899px) 118vw, min(82vw, 133vh)", "next": "(max-width: 899px) 118vw, min(86vw, 140vh)",
          "big": "(max-width: 899px) 92vw, 65vw", "band": "(max-width: 899px) 92vw, 53vw", "half": "(max-width: 899px) 92vw, min(44vw, 72vh)"}


def board(slug, link=None, first=False, name="", place="hero"):
    g = ALSO.get(slug) or GAMES[slug]
    sizes = PLACES[place]
    tag, extra = ("a", f' href="{link}" tabindex="-1" aria-hidden="true" data-game="{slug}"') if link else ("div", "")
    extra += f' id="{name}"' if name else ""
    return (f'<{tag} class="board"{extra}{film_attrs("boards/" + slug)} style="--head:{g["head"]}{f";--slab:{g['slab']}" if "slab" in g else ""};{f"view-transition-name:{slug}" if slug in GAMES else ""}">'
            f'{picture("boards/" + slug, "" if link else g["alt"], sizes, first)}</{tag}>')


def after(slug):
    """The next game, running off the end of the page."""
    if slug in GAMES:
        name, art, kind = GAMES[slug]["name"], board(slug, f"{slug}.html", place="next"), "next"
    else:
        name, art = OTHERS[slug]
        art = (f'<a class="film" href="{slug}.html" tabindex="-1" aria-hidden="true" data-game="{slug}"{film_attrs(art)} style="view-transition-name:{slug}">'
               f'{picture(art, "", "(max-width: 899px) 100vw, min(62vw, 101vh)")}</a>')
        kind = "next flat"
    return (f'<section class="{kind} ground" data-g="{slug}">\n{art}\n'
            f'<div class="tag"><p>Next</p><h2><a href="{slug}.html" data-game="{slug}">{name}</a></h2></div>\n</section>')


WIDE = "(max-width: 899px) 178vw, 100vw"   # square on a phone, so only the middle of a wider picture shows


def film(name, alt, sizes=WIDE, first=False, at="", known=""):
    # at: which part of a wide film a square one shows. known: the name it keeps from one page to the next.
    style = ";".join(([f"--at:{at}"] if at else []) + ([f"view-transition-name:{known}"] if known else []))
    where = f' style="{style}"' if style else ""
    return f'<div class="film"{film_attrs(name)}{where}>{picture(name, alt, sizes, first)}</div>'


def code(head, body):
    where, what = [s.strip() for s in head.split("|")]
    repo, path = where.split(" ", 1)
    body = html.escape(body.strip("\n").rstrip(), quote=False)
    body = re.sub(r"^(?: {4})+", lambda m: "\t" * (len(m[0]) // 4), body, flags=re.M)  # so a phone can indent by less
    # Comments go quiet, and the language's own words take the game's colour.
    words = r"\b(?:if|else|for|foreach|while|return|continue|try|finally|new|void|int|float|bool|var|null|true|false|out|out var|in|public|private)\b"
    body = re.sub(rf"(//[^\n]*)|({words})", lambda m: f"<i>{m[1]}</i>" if m[1] else f"<b>{m[2]}</b>", body)
    # Each line is its own piece, so a long one folds under itself, after a dot or a bracket, instead of running off the page.
    body = re.sub(r"(?<=[A-Za-z_)\]])\.(?=[A-Za-z])|\((?=[^)\s])", lambda m: m[0] + "<wbr>", body)
    body = "".join(f'<span style="--i:{len(l) - len(l.lstrip(chr(9)))}">{l}\n</span>' for l in body.split("\n"))
    url = f"https://github.com/OliverNealDev/{repo}/blob/HEAD/{path}"
    return (f'<figure class="code"><figcaption>{what} <a href="{url}">{os.path.basename(path)}</a></figcaption>'
            f'<pre><code>{body}</code></pre></figure>')


def fill(text):
    text = re.sub(r"\{\{filmdata (.*?)\}\}", lambda m: film_attrs(m[1].strip()), text)
    text = re.sub(r"\{\{code (.*?)\}\}\n(.*?)\{\{end\}\}", lambda m: code(m[1], m[2]), text, flags=re.S)

    def one(m):
        kind, rest = m[1], [s.strip() for s in m[2].split("|")]
        if kind == "board":
            slug, *opt = rest[0].split()
            name = next((o[3:] for o in opt if o.startswith("id=")), "")
            return board(slug, f"{slug}.html" if "link" in opt else None, "first" in opt, name, next((o for o in opt if o in PLACES), "band" if "link" in opt else "hero"))
        if kind == "next":
            return after(rest[0])
        first = rest[-1] == "first"
        if kind == "film":
            at = next((r[3:] for r in rest[2:] if r.startswith("at ")), "")
            known = next((r[3:] for r in rest[2:] if r.startswith("as ")), "")
            size = next((r for r in rest[2:] if not r.startswith(("at ", "as ")) and r != "first"), WIDE)
            return film(rest[0], rest[1], size, first or "first" in rest, at, known)
        if kind == "pic":
            return picture(rest[0], rest[1], rest[2] if len(rest) > 2 else "(max-width: 899px) 95vw, 70vw", first, capped=True)
        if kind == "links":
            return links(rest[0])
        raise SystemExit("unknown part: " + m[0])
    return re.sub(r"\{\{(\w+) (.*?)\}\}", one, text)


def links(slug):
    repos = {"cyber-station": "CyberStation", "minimalists": "Minimalists", "wanted": "Wanted", "unicellular": "Unicellular",
             "tile-turfer": "TileTurfer", "pinnable": "Pinnable", "tank-game": "NetcodeTankGame"}
    out = []
    if slug not in ("tank-game",):
        out.append(f'<a href="https://olivernealdev.itch.io/{slug}">Play in your browser</a>')
    out.append(f'<a href="https://github.com/OliverNealDev/{repos[slug]}">Source on GitHub</a>')
    return "".join(out)


def day(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def posts():
    out = []
    for p in json.loads(read(HERE, "posts.json")):
        shots = "".join(
            f'<img src="{fresh(i["src"])}" alt="{html.escape(i["alt"])}" width="{i["w"]}" height="{i["h"]}" style="--shape:{i["w"] / i["h"]:.3f}{";--tall:140px" if "/logos/" in i["src"] else ""}" loading="lazy" decoding="async">'
            for i in p["images"])
        out.append(f'<article class="post" id="{p["date"]}"><h2><time datetime="{p["date"]}">{day(p["date"])}</time></h2>'
                   f'<div><p class="text">{html.escape(p["text"], quote=False)}</p><div class="shots">{shots}</div>'
                   f'<p class="links"><a href="{p["url"]}">This post on LinkedIn</a></p></div></article>')
    return "\n".join(out)


def latest_shot():
    i = json.loads(read(HERE, "posts.json"))[0]["images"][0]
    return f'<img src="{fresh(i["src"])}" alt="{html.escape(i["alt"])}" width="{i["w"]}" height="{i["h"]}" loading="lazy" decoding="async">'


def latest():
    p = json.loads(read(HERE, "posts.json"))[0]
    return p["date"], day(p["date"]), html.escape(p["text"].split("\n")[0], quote=False)


def head(meta, url):
    title, desc = html.escape(meta["title"]), html.escape(meta["description"])
    og = SITE + fresh(f'og/{meta.get("og", "home")}.jpg')
    full = SITE + ("" if url == "index.html" else url)
    robots = '<meta name="robots" content="noindex">\n' if meta.get("index") == "no" else f'<link rel="canonical" href="{full}">\n'
    data = read(HERE, "data", meta["data"] + ".json") if "data" in meta else ""
    data = data.replace("{{description}}", meta["description"]).replace("{{today}}", date.today().isoformat())
    data = f'<script type="application/ld+json">{json.dumps(json.loads(data), ensure_ascii=False, separators=(",", ":"))}</script>\n' if data else ""
    base = "/" if meta.get("index") == "no" else ""
    return f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{{{{first}}}}<meta name="description" content="{desc}">
{robots}<meta property="og:type" content="{'profile' if url == 'index.html' else 'website'}">
<meta property="og:site_name" content="Oliver Neal">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{full}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<meta name="color-scheme" content="light">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
<style>{{{{style}}}}</style>
{data}</head>'''


def top(url, base, films):
    home = url == "index.html"
    at = "" if home else base + "index.html"
    if base == "/":
        at = "/"
    here = lambda u: ' aria-current="page"' if url == u else ""
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="top">
<p class="who"><a href="{at or '#top'}">Oliver Neal</a><span>Technical Director<i>, Shiverbug Studios</i></span></p>
<div class="end">{PAUSE if films else ""}<nav aria-label="Site"><a href="{at}#work">Games</a><a class="roomy" href="{base}out-of-water.html"{here("out-of-water.html")}>Out of Water</a><a class="roomy" href="{at}#about">About</a><a href="{base}cv.html"{here("cv.html")}>CV</a><a class="btn" href="#contact">Contact</a></nav></div>
</header>'''


ELSEWHERE = [("GitHub", "https://github.com/OliverNealDev"), ("LinkedIn", "https://www.linkedin.com/in/oliverjackneal/"), ("itch.io", "https://olivernealdev.itch.io"),
             ("YouTube", "https://www.youtube.com/@OliverNealDev"), ("X", "https://x.com/OliverNealDev"), ("Bluesky", "https://bsky.app/profile/olivernealdev.bsky.social"), ("Instagram", "https://www.instagram.com/oliverneal04/")]


def foot(url, base, paused):
    stop = "" if paused else '<button type="button" data-motion hidden>Pause motion</button>'   # only where the header hasn't got one
    games = "".join(f'<li><a href="{base}{slug}.html">{name}</a></li>' for slug, name in
                    [(k, OTHERS[k][0]) for k in ("out-of-water", "cyber-station")] + [(k, v["name"]) for k, v in GAMES.items()] + [(k, OTHERS[k][0]) for k in ("tank-game", "space-bar", "pinnable")])
    games += '<li><a href="https://jurgenwithwings.itch.io/candycorporate">Candy Corporate</a></li>'   # its page is on itch.io
    away = "".join(f'<li><a href="{u}">{n}</a></li>' for n, u in ELSEWHERE)
    return f'''<footer class="foot" id="contact">
<div class="mail"><h2>Get in touch</h2>
<p><a class="address" href="mailto:{EMAIL}">{EMAIL}</a></p></div>
<nav aria-label="Games"><h3>Games</h3><ul>{games}</ul></nav>
<nav aria-label="Elsewhere"><h3>Elsewhere</h3><ul>{away}</ul></nav>
<nav aria-label="More"><h3>More</h3><ul><li><a href="{base}cv.html">CV</a></li><li><a href="{base}posts.html">Posts</a></li><li><a href="{base}privacy.html">Privacy</a></li></ul></nav>
<p class="end">© {date.today().year} Oliver Neal {stop}</p></footer>'''


def parts(body):
    """A game page's own headings, beside its board, so a reader can see what's explained and go straight to it."""
    found = []

    def name(m):
        slug = re.sub(r"[^a-z0-9]+", "-", m[1].lower().replace("’", "")).strip("-")
        found.append(f'<a href="#{slug}">{m[1]}</a>')
        return f'<section class="sec" id="{slug}">\n<h2>{m[1]}</h2>'
    body = re.sub(r'<section class="sec">\n<h2>(.*?)</h2>', name, body)
    return body.replace("</section>", f'<nav class="parts" aria-label="On this page">{"".join(found)}</nav>\n</section>', 1)


def sitemap(urls):
    today = date.today().isoformat()
    rows = "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + rows + "</urlset>\n")


def build():
    pages, listed = {}, []
    js = read(ROOT, "site.js")
    with open(os.path.join(ROOT, "fonts", "special-gothic.woff2"), "rb") as f:   # inside the page, or it would be drawn twice: once without the typeface and once with
        face = "data:font/woff2;base64," + base64.b64encode(f.read()).decode()
    css = tidy_css(read(ROOT, "site.css")).replace("fonts/special-gothic.woff2", face)
    for f in sorted(os.listdir(os.path.join(HERE, "pages"))):
        front, body = read(HERE, "pages", f).split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
        base = "/" if meta.get("index") == "no" else ""
        if "{{posts}}" in body:
            body = body.replace("{{posts}}", posts())
        if "{{latest" in body:
            iso, nice, first = latest()
            body = body.replace("{{latest-date}}", f'<time datetime="{iso}">{nice}</time>').replace("{{latest-words}}", first).replace("{{latest-link}}", f"posts.html#{iso}").replace("{{latest-shot}}", latest_shot())
        body = fill(body)
        films = "data-film=" in body.split('<section class="next')[0]   # the next game's film at the foot has its own button there
        if '<section class="hero' in body:
            body = parts(body) if '<section class="sec">' in body and meta.get("parts") != "no" else body
            if "data-film=" in body.split("</section>", 1)[0]:
                body = body.replace("</section>", f"{PAUSE_LOW}\n</section>", 1)
        elif "data-film=" in body.split("</figure>")[0]:
            body = body.replace("</figure>", f"{PAUSE_LOW}\n</figure>", 1)
        slug = f[:-5]
        cls = (f' class="{meta["class"]}"' if "class" in meta else "")
        ground = slug if slug in GAMES or slug in OTHERS else "out-of-water" if f == "index.html" else ""
        top_of = head(meta, f).replace('<html lang="en-GB">', f'<html lang="en-GB" data-g="{ground}">') if ground else head(meta, f)
        if '<section class="hero' in body and "data-film=" in body.split("</section>", 1)[0]:   # before the opening is drawn
            body = body.replace("</section>", f"<script>{script_for(body, js, 'carry')}</script>\n</section>", 1)
        out = f'{top_of}\n<body id="top"{cls}>\n{top(f, base, films)}\n<main id="main">\n{body.strip()}\n</main>\n{foot(f, base, films)}\n<script>{script_for(body, js)}</script>\n</body>\n</html>\n'
        # Cloudflare swaps an address for "[email protected]" until a script puts it back, unless it's told not to.
        out = re.sub(r'<a [^>]*href="mailto:.*?</a>', r'<!--email_off-->\g<0><!--/email_off-->', out)
        odd = {c for c in html.unescape(re.sub(r"<(script|style)\b.*?</\1>|<[^>]*>", "", out, flags=re.S)) if ord(c) < 0x2600} - LETTERS
        if odd:
            raise SystemExit(f"{f}: the typeface has no {' '.join(sorted(odd))}. Add it to LETTERS and run python _src/font.py")
        # The opening picture is asked for in the first line or two, ahead of the typeface and the styles.
        lead = re.search(r'<source type="image/avif" (srcset="[^"]*") (sizes="[^"]*")><img[^>]*fetchpriority="high"', body)
        out = out.replace("{{first}}", f'<link rel="preload" as="image" type="image/avif" image{lead[1]} image{lead[2]} fetchpriority="high">\n' if lead else "", 1)
        out = out.replace("{{style}}", style_for(out, css), 1)
        with open(os.path.join(ROOT, f), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out)
        pages[f] = (len(out), len(re.sub(r"<[^>]+>|\s+", " ", body).split()))
        if meta.get("index") != "no":
            listed.append(SITE + ("" if f == "index.html" else f))
    sitemap(sorted(listed))
    for f, (size, words) in pages.items():
        print(f"{f:22} {size / 1024:6.1f} KB  {words:5} words")


if __name__ == "__main__":
    build()
