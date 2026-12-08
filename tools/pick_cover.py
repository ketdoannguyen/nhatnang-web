"""Chọn ảnh bìa đẹp nhất cho một sản phẩm từ những ảnh xem thử đã dựng (site/p/<id>/).

Thứ tự ưu tiên: có slide thì chỉ xét slide; không có slide mới xét video (poster, khung hình trailer); cuối cùng mới đến trang giáo án / tài liệu.
Slide đầu (trang bìa bài giảng) được chọn trước nếu đủ đẹp, rõ ràng (điểm >= 0.6); nếu không thì lấy ảnh điểm cao nhất trong nhóm.
Điểm: nhiều màu + nhiều chi tiết, trừ điểm nếu có mảng trống lớn (khung video để trống, nền trắng),
quá nhiều nền trắng, hoặc khung hình tối (đoạn chuyển cảnh).
Muốn chỉ định tay: trong sources/<tệp>.json thêm "cover_from": "slide2-03" hoặc "trailer1@12" (giây).

Chạy riêng:  python tools/pick_cover.py                (mọi sản phẩm)
             python tools/pick_cover.py <id> [--sheet]  (một sản phẩm; --sheet xuất bảng so sánh vào tmp/covers/)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TMP = ROOT / "tmp" / "covers"
W, H = 720, 405


def _load(path):
    im = Image.open(path).convert("RGB")
    return fit(im)


def fit(im):
    """Cắt giữa về khung 16:9."""
    r = im.width / im.height
    if r > 16 / 9:
        w = int(im.height * 16 / 9)
        im = im.crop(((im.width - w) // 2, 0, (im.width - w) // 2 + w, im.height))
    elif r < 16 / 9:
        h = int(im.width * 9 / 16)
        im = im.crop((0, 0, im.width, h))          # giữ phần trên (tiêu đề, nhân vật thường ở trên)
    return im.resize((W, H), Image.LANCZOS)


def frame(mp4, t, tmp):
    out = tmp / f"_f{mp4.stem}_{t}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", str(out)], check=False)
    return _load(out) if out.exists() else None


def candidates(pdir, tmp):
    """Có slide thì chỉ xét slide (không cắt khung hình video cho đỡ tốn thời gian).
    Không có slide thì xét video (poster + khung hình trailer). Không có cả hai mới xét trang giáo án / tài liệu."""
    slides = sorted(pdir.glob("slide*-[0-9][0-9].webp"))
    if slides:
        return [(f.stem, _load(f)) for f in slides]
    c = [(f.stem, _load(f)) for f in sorted(pdir.glob("poster*.webp"))]
    for mp4 in sorted(pdir.glob("trailer*.mp4")):
        try:
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)]).decode())
        except Exception:
            continue
        for t in range(2, int(dur) - 1, 4):
            im = frame(mp4, t, tmp)
            if im is not None:
                c.append((f"{mp4.stem}@{t}", im))
    if c:
        return c
    docs = sorted(list(pdir.glob("word*-[0-9][0-9].webp")) + list(pdir.glob("doc*-[0-9][0-9].webp")))
    return [(f.stem, _load(f)) for f in docs]


def score(im):
    a = np.asarray(im.resize((320, 180))).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    rg, yb = r - g, 0.5 * (r + g) - b
    colorful = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    gray = a.mean(axis=2)
    gx, gy = np.abs(np.diff(gray, axis=1)), np.abs(np.diff(gray, axis=0))
    detail = gx.mean() + gy.mean()
    blocks = gray[:176, :320].reshape(11, 16, 20, 16).swapaxes(1, 2).reshape(-1, 256)
    flat = (blocks.std(axis=1) < 5).mean()                       # mảng trơn (khung trống, nền phẳng)
    white = ((a > 232).all(axis=2)).mean()                       # nền trắng
    lum = gray.mean()
    dark = max(0.0, (70 - lum) / 70)                             # khung hình tối
    s = 0.55 * min(colorful / 60, 1.5) + 0.45 * min(detail / 22, 1.5) - 1.1 * flat - 0.8 * white - 1.2 * dark
    return round(float(s), 3), dict(color=round(float(colorful), 1), detail=round(float(detail), 1),
                                    flat=round(float(flat), 2), white=round(float(white), 2), lum=round(float(lum)))


def choose(pid, cover_from=None, sheet=False):
    pdir = SITE / "p" / pid
    tmp = TMP / pid
    tmp.mkdir(parents=True, exist_ok=True)
    cands = candidates(pdir, tmp)
    if not cands:
        return None
    def rank(name, im):
        sc, info = score(im)
        if name.endswith("@2"):                                  # khung mở đầu video thường là màn tên bài
            sc += 0.15
        return (round(sc, 3), info)
    def group(name):                                             # ưu tiên: slide > video > giáo án / tài liệu
        return 0 if name.startswith("slide") else 1 if name.startswith(("trailer", "poster")) else 2
    def first_ok(x):                                             # slide đầu đẹp, rõ ràng (điểm >= 0.6) thì lấy slide đầu
        return 0 if x[1].startswith("slide") and x[1].endswith("-01") and x[0][0] >= 0.6 else 1
    scored = sorted(((rank(name, im), name, im) for name, im in cands), key=lambda x: (group(x[1]), first_ok(x), -x[0][0]))
    pick = None
    if cover_from:
        pick = next((x for x in scored if x[1] == cover_from), None)
        if pick is None and "@" in cover_from:                   # thời điểm trailer chưa có trong ứng viên
            stem, t = cover_from.split("@")
            im = frame(pdir / f"{stem}.mp4", t, tmp)
            pick = (score(im), cover_from, im) if im else None
    pick = pick or scored[0]
    pick[2].save(pdir / "cover.webp", "WEBP", quality=82, method=6)
    if sheet:
        cols, tw, th = 5, 288, 162
        rows = (len(scored) + cols - 1) // cols
        sh = Image.new("RGB", (cols * tw, rows * (th + 18)), "white")
        d = ImageDraw.Draw(sh)
        for i, ((s, _), name, im) in enumerate(scored):
            x, y = (i % cols) * tw, (i // cols) * (th + 18)
            sh.paste(im.resize((tw - 4, th - 4)), (x + 2, y + 2))
            d.text((x + 4, y + th), f"{name}  {s}" + ("  <== PICK" if name == pick[1] else ""), fill="red" if name == pick[1] else "black")
        sh.save(TMP / f"{pid}.jpg", quality=80)
    for f in tmp.glob("_f*.png"):
        f.unlink()
    return pick[1]


def overrides():
    o = {}
    for f in (ROOT / "sources").glob("*.json"):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
            if c.get("cover_from"):
                o[c["id"]] = c["cover_from"]
        except Exception:
            pass
    return o


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sheet = "--sheet" in sys.argv
    ids = args or [p["id"] for p in json.loads((SITE / "data" / "products.json").read_text(encoding="utf-8"))["products"]]
    ov = overrides()
    for pid in ids:
        print(pid, "->", choose(pid, ov.get(pid), sheet))
