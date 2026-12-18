"""Draws overlays on every output frame and encodes the silent video.
usage: python compose.py RENDERS_DIR OUT.mp4"""
import sys, os, json, subprocess, tempfile
from multiprocessing import Pool
from PIL import Image
from timeline import TOTAL, FPS, source
from overlay import draw

rdir, outmp4 = sys.argv[1], sys.argv[2]
# fixed folder: Python 3.14 starts pool workers fresh, so a per-process temp dir would differ
fdir = os.path.abspath("frames")
os.makedirs(fdir, exist_ok=True)


def one(f):
    sid = source(f)
    base = Image.open(os.path.join(rdir, sid + ".jpg"))
    pts = json.load(open(os.path.join(rdir, sid + ".json")))
    draw(base, pts, f).save(os.path.join(fdir, "f%04d.jpg" % f), quality=93)


if __name__ == "__main__":
    missing = sorted({source(f) for f in range(TOTAL)} - {n[:-4] for n in os.listdir(rdir) if n.endswith(".jpg")})
    if missing:
        sys.exit("missing renders: %s" % missing[:10])
    with Pool(os.cpu_count()) as p:
        p.map(one, range(TOTAL), chunksize=8)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fdir, "f%04d.jpg"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", outmp4], check=True)
    print("video", outmp4)
