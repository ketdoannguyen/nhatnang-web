"""Ghép video giới thiệu ~30 giây cho đầu trang từ chính các bài đã dựng (site/p/<id>/).

Xen kẽ: một cảnh video (2,6 s cắt từ trailer) rồi một slide bìa (chuyển động phóng nhẹ), mở và đóng bằng
thẻ thương hiệu. Không tiếng (trang tự chạy video khi lướt tới). Kết quả:
  site/p/_site/showreel.mp4, site/p/_site/showreel.webp và khoá "showreel" trong site/data/products.json.
Chạy lại mỗi khi có thêm bài:  python tools/make_showreel.py
"""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = SITE / "p" / "_site"
W, H, FPS, SEG, FADE = 1280, 720, 24, 2.9, 0.45

CARD = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Lexend;font-weight:800;src:url('{fonts}/lexend-vietnamese-800-normal.woff2')}}
@font-face{{font-family:Lexend;font-weight:800;src:url('{fonts}/lexend-latin-800-normal.woff2')}}
@font-face{{font-family:BVP;font-weight:600;src:url('{fonts}/be-vietnam-pro-vietnamese-600-normal.woff2')}}
@font-face{{font-family:BVP;font-weight:600;src:url('{fonts}/be-vietnam-pro-latin-600-normal.woff2')}}
@font-face{{font-family:DS;font-weight:700;src:url('{fonts}/dancing-script-vietnamese-700-normal.woff2')}}
@font-face{{font-family:DS;font-weight:700;src:url('{fonts}/dancing-script-latin-700-normal.woff2')}}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden}}
body{{background:radial-gradient(circle at 78% 30%,#2B3FA8 0,#16205C 46%,#0A1138 100%);color:#fff;font-family:BVP;display:grid;place-items:center;text-align:center}}
.sun{{position:absolute;right:64px;top:54px;width:170px;height:170px;border-radius:50%;background:radial-gradient(circle at 36% 34%,#FFEFA6,#FFC42E 52%,#F59A12);box-shadow:0 0 0 34px rgba(255,196,46,.12),0 0 0 80px rgba(255,196,46,.06),0 0 160px 60px rgba(255,190,40,.28)}}
h1{{font:800 96px/1 Lexend;letter-spacing:.02em;margin:0;color:#FFC42E;position:relative}}
p{{font:600 34px/1.35 BVP;margin:22px 0 0;position:relative}}
.s{{font:700 46px DS;color:#FFD866;margin-top:18px}}
.z{{display:inline-block;margin-top:34px;background:#FFC42E;color:#16205C;font:800 40px Lexend;border-radius:999px;padding:16px 38px}}
</style></head><body><div class="sun"></div><div>{body}</div></body></html>"""


def render_cards(tmp):
    from playwright.sync_api import sync_playwright
    fonts = (SITE / "assets" / "fonts").as_uri()
    cards = {
        "intro": '<h1>NHẶT NẮNG</h1><p>Giáo án Word · Bài giảng điện tử · Video AI</p><p class="s">Tận tâm &amp; chỉn chu trong từng chi tiết</p>',
        "outro": '<h1>NHẶT NẮNG</h1><p>Bài nào cũng có sẵn, sửa theo ý thầy cô</p><span class="z">Zalo 0773 314 025</span>',
    }
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for k, body in cards.items():
            f = tmp / f"{k}.html"
            f.write_text(CARD.format(fonts=fonts, body=body), encoding="utf-8")
            pg.goto(f.as_uri())
            pg.wait_for_timeout(500)
            out[k] = tmp / f"{k}.png"
            pg.screenshot(path=str(out[k]))
        b.close()
    return out


def run(*a):
    subprocess.run([str(x) for x in a], check=True)


def still(img, dst, zoom_in=True):
    """Ảnh tĩnh -> đoạn SEG giây, phóng nhẹ cho có chuyển động."""
    n = int(SEG * FPS)
    z = "min(zoom+0.0011,1.09)" if zoom_in else "if(eq(on,0),1.09,max(zoom-0.0011,1))"
    run("ffmpeg", "-v", "error", "-y", "-loop", 1, "-i", img, "-t", SEG,
        "-vf", f"scale=2560:1440:force_original_aspect_ratio=increase,crop=2560:1440,zoompan=z='{z}':d={n}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},format=yuv420p",
        "-frames:v", n, "-c:v", "libx264", "-crf", 16, "-preset", "fast", "-an", dst)


def clip(mp4, t, dst):
    run("ffmpeg", "-v", "error", "-y", "-ss", t, "-i", mp4, "-t", SEG,
        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p",
        "-c:v", "libx264", "-crf", 16, "-preset", "fast", "-an", dst)


def plan():
    """Chọn cảnh: bài có trailer cho một cảnh video, bài có slide cho một slide bìa; xen kẽ, tối đa 10 cảnh."""
    db = json.loads((SITE / "data" / "products.json").read_text(encoding="utf-8"))
    vids, slides = [], []
    for p in db["products"]:
        d = SITE / "p" / p["id"]
        tr = sorted(d.glob("trailer*.mp4"))
        sl = sorted(d.glob("slide*-01.webp"))
        if tr:
            cf = p.get("coverFrom") or ""
            t = float(cf.split("@")[1]) if cf.startswith(tr[0].stem + "@") else 4.0
            vids.append(("clip", tr[0], max(0.5, min(t, 24))))
        if sl:
            slides.append(("still", d / "cover.webp" if (d / "cover.webp").exists() else sl[0], None))
    seq = []
    while (vids or slides) and len(seq) < 10:
        if vids:
            seq.append(vids.pop(0))
        if slides and len(seq) < 10:
            seq.append(slides.pop(0))
    return db, seq


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    db, seq = plan()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        cards = render_cards(tmp)
        parts = []
        still(cards["intro"], tmp / "s00.mp4", zoom_in=False)
        parts.append(tmp / "s00.mp4")
        for i, (kind, src, at) in enumerate(seq, 1):
            dst = tmp / f"s{i:02d}.mp4"
            if kind == "clip":
                clip(src, at, dst)
            else:
                still(src, dst, zoom_in=i % 4 != 0)
            parts.append(dst)
        still(cards["outro"], tmp / "s99.mp4")
        parts.append(tmp / "s99.mp4")
        # nối bằng hiệu ứng mờ chuyển (xfade)
        args, fl, last = [], [], "0:v"
        for p in parts:
            args += ["-i", p]
        for k in range(1, len(parts)):
            off = k * (SEG - FADE)
            fl.append(f"[{last}][{k}:v]xfade=transition=fade:duration={FADE}:offset={off:.3f}[v{k}]")
            last = f"v{k}"
        out = OUT / "showreel.mp4"
        run("ffmpeg", "-v", "error", "-y", *args, "-filter_complex", ";".join(fl), "-map", f"[{last}]",
            "-c:v", "libx264", "-crf", 29, "-preset", "slow", "-maxrate", "1500k", "-bufsize", "3000k",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", out)
        run("ffmpeg", "-v", "error", "-y", "-ss", 0.8, "-i", out, "-frames:v", 1, "-c:v", "libwebp", "-quality", 82, OUT / "showreel.webp")
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)]).decode())
    db["showreel"] = {"src": "p/_site/showreel.mp4", "poster": "p/_site/showreel.webp", "seconds": round(dur)}
    (SITE / "data" / "products.json").write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ showreel {dur:.1f} s, {out.stat().st_size / 1e6:.1f} MB, {len(parts)} cảnh")


if __name__ == "__main__":
    main()
