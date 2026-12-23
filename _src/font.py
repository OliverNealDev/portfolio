"""Makes fonts/special-gothic.woff2 from the whole typeface: only the characters the site uses.

    python _src/font.py

Needs fontTools and brotli. The list of characters is LETTERS in build.py.
"""
import os
from fontTools import subset
from fontTools.ttLib import TTFont
from build import HERE, LETTERS, ROOT

font = TTFont(os.path.join(HERE, "fonts", "special-gothic.woff2"))
options = subset.Options(layout_features=["kern", "liga", "locl"], notdef_outline=True)
cut = subset.Subsetter(options)
cut.populate(unicodes=[ord(c) for c in LETTERS if c >= " "])
cut.subset(font)
font.flavor = "woff2"
out = os.path.join(ROOT, "fonts", "special-gothic.woff2")
font.save(out)
print(f"{os.path.getsize(out) / 1024:.1f} KB")
