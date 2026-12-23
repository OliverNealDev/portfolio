"""Cuts the longer AV1 films into one-second pieces, so site.js can fetch them as they're watched. The picture isn't touched.

    python _src/pieces.py

Needs ffmpeg. Films shorter than eight seconds are left whole, and so is anything already cut.
"""
import os, pathlib, subprocess

MEDIA = pathlib.Path(__file__).resolve().parent.parent / "media"
for film in sorted(MEDIA.rglob("*.av1.mp4")):
    with open(film, "rb") as f:
        if b"sidx" in f.read(4096):
            continue
    long = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(film)], capture_output=True, text=True, check=True).stdout
    if float(long) < 8:
        continue
    cut = film.with_suffix(".cut.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(film), "-c", "copy", "-frag_duration", "1000000",
                    "-movflags", "+dash+global_sidx+empty_moov+default_base_moof", str(cut)], check=True)
    before = film.stat().st_size
    os.replace(cut, film)
    print(film.relative_to(MEDIA), before, "->", film.stat().st_size)
