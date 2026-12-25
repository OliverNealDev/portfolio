# oliverneal.dev

My portfolio: [oliverneal.dev](https://oliverneal.dev).

Plain HTML, CSS and a little JavaScript, served from `main` by GitHub Pages. No framework, and nothing loads from anywhere else except a visit counter and Cloudflare’s speed measurement, both without cookies.

## Changing a page

The words live in `_src/pages/`, one file per page. Edit one, then:

```bash
python _src/build.py
```

That writes the finished pages into the root of the repository, along with `sitemap.xml`. It needs Python 3 and Pillow. Don't edit the pages in the root by hand, because the next build replaces them.

Each finished page carries the typeface and its own share of `site.css` and `site.js` inside it, so a browser can draw it from one file. A change to either needs a build too.

| Where | What |
|---|---|
| `_src/pages/` | The words of each page |
| `_src/posts.json` | My LinkedIn posts, newest first |
| `_src/data/` | What search engines are told about each page |
| `_src/build.py` | Puts it all together |
| `site.css`, `site.js` | The look, and the films that play as you scroll |
| `media/` | Films and pictures, each in a few sizes. The films come as AV1, HEVC and H.264, and a browser gets the smallest it can play smoothly |
| `_src/font.py` | Cuts the typeface down to the characters the site uses |
| `_src/pieces.py` | Cuts the longer films into one-second pieces, so a page only fetches what's being watched. Run it after adding a film, then build |
| `llms.txt` | A plain-text summary of the site |

## The CV

`Oliver_Neal_CV.pdf` is `cv.html` printed, so the two always say the same thing. After changing the CV:

```bash
python _src/cv_pdf.py
```

It needs Playwright and Microsoft Edge.

## Looking at it locally

```bash
python _src/serve.py
```

Then open <http://127.0.0.1:8347>.

## Licences

The typeface is [Special Gothic](https://github.com/AlistairMcCready/Special-Gothic) by Alistair McCready, under the SIL Open Font License (`fonts/special-gothic-licence.txt`). The words, films and pictures are mine, except the Out of Water films and pictures, which are Shiverbug Studios', and the Space Bar Simulator pictures, which are our team's.
