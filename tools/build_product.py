#!/usr/bin/env python3
"""Tạo bộ xem thử cho sản phẩm và ghi vào site/data/products.json.

Dùng:  python3 tools/build_product.py sources/<ten>.json [sources/<ten2>.json ...]
       python3 tools/build_product.py --all          (chạy mọi tệp trong sources/, trừ tệp bắt đầu bằng _)

Mỗi tệp trong sources/ mô tả MỘT sản phẩm (xem sources/_mau.json). Các loại phần:
  video : cắt trailer, gắn cứng dấu chìm, tạo ảnh bìa
  slide : lấy N slide đầu từ PDF xem nhanh (hoặc tự xuất từ .pptx), đóng dấu chìm, phần còn lại làm mờ
  word  : thay thông tin riêng (lớp, ngày, trường...) trong .docx, xuất PDF, lấy K trang đầu
  pdf   : tài liệu PDF bất kì (bản ý tưởng, phiếu học tập): lấy K trang đầu
Ảnh giới thiệu (hero): nền + nhân vật + đạo cụ lấy thẳng từ file .pptx, từ ảnh rời, hoặc từ một khung hình video.
File gốc KHÔNG được chép vào site/. Chỉ ảnh/clip xem thử nằm trong site/p/<id>/.

Thêm loại phần mới: viết hàm part_<loai>(cfg, part, out, tmp, i) trả về dict, thêm vào PART_BUILDERS;
phía web thêm một mục cùng tên trong PARTS (assets/js/app.js).
"""
import datetime, io, json, os, re, shutil, subprocess, sys, tempfile, traceback, zipfile
from pathlib import Path
from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parent.parent
SITE, TOOLS = ROOT / "site", ROOT / "tools"
DATA = SITE / "data" / "products.json"
WM_TILE = Image.open(TOOLS / "wm_tile.png").convert("RGBA")
WM_BADGE = Image.open(TOOLS / "wm_badge.png").convert("RGBA")
NAVY = (22, 32, 92)
# Tệp sources viết đường dẫn kiểu Windows. Khi chạy trong máy ảo của Claude, các ổ được gắn ở ~/mnt/...
# Có thể khai thêm bằng biến môi trường NN_MOUNTS="D:/GiaoAn=/duong/dan;D:/GenVideoAI=/duong/dan2".
MOUNTS = [tuple(x.split("=", 1)) for x in os.environ.get("NN_MOUNTS", "").split(";") if "=" in x]
MOUNTS += [(w, m) for w, m in (("D:/GiaoAn", "~/mnt/GiaoAn"), ("D:/GenVideoAI", "~/mnt/D:--GenVideoAI")) if Path(m).expanduser().exists()]
# Luôn xoá ngày tháng cụ thể trong giáo án; lớp, trường, tên riêng khai trong "redact" của từng sản phẩm
DEFAULT_REGEX = [(r"\b\d{1,2}\s*/\s*\d{1,2}\s*/\s*20\d{2}\b", "……/……/20……"), (r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+20\d{2}", "ngày …… tháng …… năm 20……")]


def P(p):
    s = str(p).replace("\\", "/")
    for win, mnt in MOUNTS:
        if s.lower().startswith(win.lower() + "/"):
            return Path(mnt).expanduser() / s[len(win) + 1:]
    return Path(s).expanduser()


def run(*args):
    subprocess.run([str(a) for a in args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def rel(path):
    return str(path.relative_to(SITE)).replace("\\", "/")


def webp(im, path, q=82):
    path.parent.mkdir(parents=True, exist_ok=True)
    (im if im.mode == "RGBA" else im.convert("RGB")).save(path, "WEBP", quality=q, method=6)
    return rel(path)


def watermark(im, opacity=0.27, badge=True):
    """Phủ dấu chìm lặp chéo. Ảnh sáng (trang giấy) dùng chữ xanh navy, ảnh màu dùng chữ trắng."""
    im = im.convert("RGBA")
    W, H = im.size
    light = ImageStat.Stat(im.convert("L").resize((64, 64))).mean[0] > 205
    s = max(0.5, W / 1500)
    t = WM_TILE.resize((int(WM_TILE.width * s), int(WM_TILE.height * s)), Image.LANCZOS)
    a = t.getchannel("A")
    if light:
        t = Image.new("RGBA", t.size, NAVY + (0,))
        opacity = 0.22
    t.putalpha(a.point(lambda v: int(v * opacity)))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    step, row, y = int(t.height * 0.84), 0, -t.height // 3
    while y < H:
        x = -t.width // 2 if row % 2 else -t.width // 8
        while x < W:
            layer.paste(t, (x, y), t)
            x += t.width
        y += step
        row += 1
    im = Image.alpha_composite(im, layer)
    if badge:
        b = WM_BADGE.resize((int(WM_BADGE.width * s * 1.05), int(WM_BADGE.height * s * 1.05)), Image.LANCZOS)
        b = b.crop(b.getbbox())
        im.alpha_composite(b, (W - b.width - int(14 * s), H - b.height - int(12 * s)))
    return im.convert("RGB")


def pdf_pages(pdf):
    out = subprocess.check_output(["pdfinfo", str(pdf)], stderr=subprocess.DEVNULL).decode()
    return int(re.search(r"Pages:\s+(\d+)", out).group(1))


def render_pdf(pdf, first, last, width, tmp, prefix):
    run("pdftoppm", "-f", first, "-l", last, "-scale-to-x", width, "-scale-to-y", -1, "-png", pdf, tmp / prefix)
    return [Image.open(p) for p in sorted(tmp.glob(prefix + "-*.png"))]


def office_to_pdf(src, tmp):
    run("soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, src)
    return tmp / (Path(src).stem + ".pdf")


def reel(pdf, shown, width, out, prefix, tmp, badge, q):
    return [webp(watermark(im, badge=badge), out / f"{prefix}-{i + 1:02d}.webp", q) for i, im in enumerate(render_pdf(pdf, 1, shown, width, tmp, "p"))]


# ---------- các loại phần của sản phẩm ----------
def part_slide(cfg, part, out, tmp, i):
    if part.get("pdf"):
        pdf = P(part["pdf"])
    else:   # chưa có PDF xem nhanh: tự xuất từ .pptx (phông chữ có thể lệch so với PowerPoint)
        src = tmp / "deck.pptx"
        shutil.copy(P(part["pptx"]), src)
        pdf = office_to_pdf(src, tmp)
    total = part.get("total") or pdf_pages(pdf)
    shown = min(part.get("shown", 8), max(1, total // 2))
    pages = reel(pdf, shown, 1280, out, f"slide{i}", tmp, True, 82)
    locked = None
    if total > shown:   # phần còn lại: thu nhỏ rồi làm mờ, chỉ còn màu sắc, không đọc được nội dung
        rest = render_pdf(pdf, shown + 1, min(pdf_pages(pdf), shown + 12), 120, tmp, "r")
        cols = 4
        rows = (len(rest) + cols - 1) // cols
        w, h = rest[0].size
        sheet = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 6) + 6), (255, 246, 227))
        for k, im in enumerate(rest):
            sheet.paste(im.convert("RGB"), (6 + (k % cols) * (w + 6), 6 + (k // cols) * (h + 6)))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5))
        locked = webp(sheet, out / f"slide{i}-locked.webp", 60)
    cfg.setdefault("_cover", Image.open(SITE / pages[0]))
    return {"type": "slide", "label": part.get("label", "Bài giảng điện tử"), "unit": "slide", "total": total, "shown": shown,
            "pages": pages, "locked": locked, "inside": part.get("inside", [])}


def redact_docx(src, dst, pairs, regexes):
    from docx import Document
    d = Document(str(src))

    def fix(par):
        full = "".join(r.text for r in par.runs)
        new = full
        for a, b in pairs:
            new = new.replace(a, b)
        for pat, b in regexes:
            new = re.sub(pat, b, new, flags=re.I)
        if new != full and par.runs:
            par.runs[0].text = new
            for r in par.runs[1:]:
                r.text = ""

    def walk(container):
        for p in container.paragraphs:
            fix(p)
        for t in container.tables:
            for row in t.rows:
                for c in row.cells:
                    walk(c)

    walk(d)
    for s in d.sections:
        for part in (s.header, s.footer, s.first_page_header, s.first_page_footer, s.even_page_header, s.even_page_footer):
            walk(part)
    d.save(str(dst))


def part_word(cfg, part, out, tmp, i):
    src = tmp / "plan.docx"
    redact_docx(P(part["docx"]), src, part.get("redact", []), DEFAULT_REGEX + [tuple(x) for x in part.get("redact_regex", [])])
    pdf = office_to_pdf(src, tmp)
    total = pdf_pages(pdf)
    shown = min(part.get("shown", 3), max(1, total // 2))
    text = subprocess.check_output(["pdftotext", "-l", str(shown), str(pdf), "-"], stderr=subprocess.DEVNULL).decode()
    (ROOT / "tmp").mkdir(exist_ok=True)
    (ROOT / "tmp" / f"{cfg['id']}-word{i}.txt").write_text(text, encoding="utf-8")   # để soát lại thông tin riêng
    for bad in part.get("must_not_contain", []):   # chốt chặn: thông tin riêng không được lọt ra trang xem thử
        if bad.lower() in text.lower():
            raise SystemExit(f"[{cfg['id']}] Trang xem thử Word còn chứa '{bad}'. Thêm vào 'redact' rồi chạy lại.")
    pages = reel(pdf, shown, 1000, out, f"word{i}", tmp, False, 80)
    cfg.setdefault("_cover", Image.open(SITE / pages[0]))
    res = {"type": "word", "label": part.get("label", "Giáo án Word"), "unit": "trang", "total": total, "shown": shown,
           "pages": pages, "inside": part.get("inside", [])}
    if part.get("tab"):                     # hai giáo án trong một bài: mỗi giáo án một tên thẻ riêng
        res["tab"] = part["tab"]
    return res


def part_pdf(cfg, part, out, tmp, i):
    pdf = P(part["pdf"])
    total = pdf_pages(pdf)
    shown = min(part.get("shown", 3), max(1, total // 2))
    pages = reel(pdf, shown, part.get("width", 1100), out, f"doc{i}", tmp, True, 80)
    cfg.setdefault("_cover", Image.open(SITE / pages[0]))
    return {"type": "pdf", "label": part.get("label", "Tài liệu"), "tab": part.get("tab", part.get("label", "Tài liệu")), "unit": "trang",
            "total": total, "shown": shown, "pages": pages, "inside": part.get("inside", [])}


def part_video(cfg, part, out, tmp, i):
    src = P(part["file"])
    dur = float(part.get("duration") or subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).decode())
    # "duration": độ dài video gốc, dùng khi "file" chỉ là đoạn đầu đã cắt sẵn của video
    start = part.get("start", 0)
    secs = int(min(part.get("seconds", 30), dur / 2))
    dst = out / f"trailer{i}.mp4"
    out.mkdir(parents=True, exist_ok=True)
    run("ffmpeg", "-y", "-ss", start, "-i", src, "-i", TOOLS / "wm_video.png", "-t", secs, "-filter_complex",
        f"[0:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24[v];[v][1:v]overlay=0:0,fade=t=out:st={secs - 0.6}:d=0.6[o]",
        "-map", "[o]", "-map", "0:a?", "-af", f"afade=t=out:st={secs - 0.8}:d=0.8", "-c:v", "libx264", "-crf", 28, "-maxrate", "1400k",
        "-bufsize", "2800k", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", dst)
    frame = tmp / "poster.png"
    run("ffmpeg", "-y", "-ss", part.get("poster_at", 1), "-i", src, "-frames:v", 1, "-vf", "scale=1280:-2", frame)
    poster_im = watermark(Image.open(frame))
    poster = webp(poster_im, out / f"poster{i}.webp")
    if part.get("cover", True):
        cfg.setdefault("_cover", poster_im)
    m, s = divmod(int(dur), 60)
    return {"type": "video", "label": part.get("label", "Video AI"), "tab": part.get("tab", "Video"),
            "total": (f"{m} phút" + (f" {s} giây" if s else "")) if m else f"{s} giây",
            "seconds": secs, "src": rel(dst), "poster": poster, "inside": part.get("inside", [])}


PART_BUILDERS = {"slide": part_slide, "word": part_word, "pdf": part_pdf, "video": part_video}


# ---------- ảnh giới thiệu (nền bài học, nhân vật, đạo cụ) ----------
def chroma_key(im):
    """Tách nền xanh lá (ảnh nhân vật sinh trên phông xanh) thành nền trong suốt, có khử viền xanh."""
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.maximum(r, b)
    d = g - m
    alpha = np.clip(1 - (d - 24) / 60, 0, 1)
    g2 = np.where(d > 0, m + d * alpha * 0.2, g)
    out = np.dstack([r, g2, b, alpha * 255]).astype("uint8")
    res = Image.fromarray(out, "RGBA")
    al = res.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    res.putalpha(al)
    return res


def cutout(im, dst, max_side):
    im = im.convert("RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((max_side, max_side), Image.LANCZOS)
    return webp(im, dst, 88), round(im.width / im.height, 3)


def pptx_hero(pptx, slide_no=1):
    """Lấy nền, nhân vật và đạo cụ ngay trong file .pptx: nền = ảnh nền của slide bìa,
    nhân vật = ảnh tách nền dáng đứng trên slide bìa, đạo cụ = ảnh tách nền gần vuông ở các slide khác."""
    z = zipfile.ZipFile(pptx)

    def load(name):
        return Image.open(io.BytesIO(z.read("ppt/media/" + name)))

    def rels(n):
        try:
            x = z.read(f"ppt/slides/_rels/slide{n}.xml.rels").decode("utf8", "ignore")
        except KeyError:
            return {}
        d = {}
        for tag in re.findall(r"<Relationship [^>]*>", x):
            i, t = re.search(r'Id="([^"]+)"', tag), re.search(r'Target="\.\./media/([^"]+)"', tag)
            if i and t:
                d[i.group(1)] = t.group(1)
        return d

    def is_cut(im):
        return im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getchannel("A").getextrema()[0] < 16

    r1 = rels(slide_no)
    xml = z.read(f"ppt/slides/slide{slide_no}.xml").decode("utf8", "ignore")
    res = {"bg": None, "char": None, "props": []}
    m = re.search(r'<p:bg>.*?r:embed="([^"]+)"', xml, flags=re.S)
    if m and r1.get(m.group(1)):
        res["bg"] = load(r1[m.group(1)])
    best = None
    for name in r1.values():
        if not name.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        im = load(name)
        w, h = im.size
        if res["bg"] is None and not is_cut(im) and w >= 1200 and 1.5 <= w / h <= 1.95:
            res["bg"] = im
        if is_cut(im) and h >= 500 and 1.25 <= h / w <= 3 and (best is None or h * w > best.size[0] * best.size[1]):
            best = im
    res["char"] = best
    n_slides = len([x for x in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", x)])
    seen = set()
    for n in range(1, n_slides + 1):
        for name in rels(n).values():
            if name in seen or not name.lower().endswith(".png"):
                continue
            seen.add(name)
            im = load(name)
            w, h = im.size
            if min(w, h) >= 450 and 0.6 <= h / w <= 1.5 and is_cut(im) and len(res["props"]) < 3:
                if len(set(im.convert("RGB").resize((24, 24)).getdata())) > 60:   # bỏ biểu tượng phẳng một màu (dấu ✓, ✗, ?)
                    res["props"].append(im)
    return res


def build_hero(cfg, out, tmp):
    h, r = cfg.get("hero", {}), {}
    bg = char = None
    props = []
    if h.get("pptx"):
        auto = pptx_hero(P(h["pptx"]), h.get("slide", 1))
        bg, char, props = auto["bg"], auto["char"], auto["props"]
        if h.get("no_char"):
            char = None
        if h.get("no_props"):
            props = []
    if h.get("bg"):
        bg = Image.open(P(h["bg"]))
    if h.get("bg_video"):   # sản phẩm chỉ có video: lấy một khung hình làm nền
        frame = tmp / "bg.png"
        run("ffmpeg", "-y", "-ss", h.get("bg_at", 2), "-i", P(h["bg_video"]), "-frames:v", 1, frame)
        bg = Image.open(frame)
    if h.get("pptx") and (h.get("char_in_pptx") or h.get("props_in_pptx")):   # chỉ định đích danh ảnh trong ppt/media
        z = zipfile.ZipFile(P(h["pptx"]))
        pick = lambda n: Image.open(io.BytesIO(z.read("ppt/media/" + n)))
        if h.get("char_in_pptx"):
            char = pick(h["char_in_pptx"])
        if h.get("props_in_pptx"):
            props = [pick(n) for n in h["props_in_pptx"]]
    if h.get("char"):
        if P(h["char"]).exists():
            char = Image.open(P(h["char"]))
            if h.get("char_key"):
                char = chroma_key(char)
        else:
            print(f"  (chưa có ảnh nhân vật {h['char']}, tạm bỏ qua)", flush=True)
    if h.get("props"):
        props = [Image.open(P(p)) for p in h["props"]]
    if bg is None:
        bg = cfg["_cover"]
    bg = bg.convert("RGB")
    if h.get("bg_crop"):   # [trái, trên, phải, dưới] theo tỉ lệ 0-1, dùng để cắt bỏ phụ đề/nhãn trong khung hình video
        l, t, rr, bb = h["bg_crop"]
        bg = bg.crop((int(bg.width * l), int(bg.height * t), int(bg.width * (1 - rr)), int(bg.height * (1 - bb))))
    bg.thumbnail((1600, 1600), Image.LANCZOS)
    r["bg"] = webp(bg, out / "hero-bg.webp", 78)
    r["bgPos"] = h.get("bg_pos", "50% 50%")
    if char is not None:
        r["char"], r["charRatio"] = cutout(char, out / "hero-char.webp", 900)
    r["props"] = [cutout(p, out / f"prop-{k + 1}.webp", 360)[0] for k, p in enumerate(props[:3])]
    return r


def level_of(grade):
    m = re.search(r"\d+", grade or "")
    if not m:
        return ""
    n = int(m.group())
    return "Tiểu học" if n <= 5 else "THCS" if n <= 9 else "THPT"


def build(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    # Thông tin riêng cần xoá (tên giáo viên, trường, lớp) KHÔNG ghi trong sources/ vì kho GitHub có thể công khai.
    # Chúng nằm ở private/<tên tệp>.json (đã loại khỏi git): {"parts": {"2": {"redact": [...], "must_not_contain": [...]}}}
    priv = ROOT / "private" / Path(cfg_path).name
    if priv.exists():
        for k, extra in json.loads(priv.read_text(encoding="utf-8")).get("parts", {}).items():
            cfg["parts"][int(k) - 1].update(extra)
    out = SITE / "p" / cfg["id"]
    if out.exists():
        shutil.rmtree(out)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        parts = []
        for i, part in enumerate(cfg["parts"], 1):
            sub = tmp / f"part{i}"
            sub.mkdir()
            parts.append(PART_BUILDERS[part["type"]](cfg, part, out, sub, i))
        hero = build_hero(cfg, out, tmp)
    cover = cfg["_cover"].copy()
    cover.thumbnail((720, 720), Image.LANCZOS)
    keep = ("id", "code", "category", "order", "title", "concept", "subject", "grade", "book", "lesson", "duration",
            "kinds", "status", "summary", "highlights", "extras", "theme")
    entry = {k: cfg[k] for k in keep if k in cfg}
    entry.update(level=cfg.get("level") or level_of(cfg.get("grade")), cover=webp(cover, out / "cover.webp", 80), hero=hero, parts=parts,
                 added=cfg.get("added", datetime.date.today().isoformat()))
    try:                                    # chọn ảnh bìa đẹp nhất: slide > video > giáo án (xem tools/pick_cover.py)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import pick_cover
        entry["coverFrom"] = pick_cover.choose(cfg["id"], cfg.get("cover_from"))
    except Exception as e:
        print(f"  (không chọn được ảnh bìa tự động: {e})", flush=True)
    if cfg.get("cover_image"):              # ảnh bìa thiết kế riêng (bộ giáo án Word không có slide)
        import pick_cover
        pick_cover.fit(Image.open(P(cfg["cover_image"])).convert("RGB")).save(out / "cover.webp", "WEBP", quality=82, method=6)
        entry["coverFrom"] = "cover_image"
    db = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"categories": [], "products": []}
    db["products"] = sorted([p for p in db["products"] if p["id"] != entry["id"]] + [entry], key=lambda p: (p.get("order", 99), p["id"]))
    db["updated"] = datetime.date.today().isoformat()
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    try:                                    # trang riêng cho từng bài (link chia sẻ có ảnh bìa, mã QR, sitemap)
        import make_pages
        make_pages.main()
    except Exception as e:
        print(f"  (không tạo được trang riêng cho bài: {e})", flush=True)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6
    print(f"✓ {entry['id']}: " + ", ".join(f"{p['type']} {p.get('shown', p.get('seconds'))}/{p.get('total')}" for p in parts)
          + f" · hero {'có nhân vật' if hero.get('char') else 'không nhân vật'}, {len(hero['props'])} đạo cụ · {size:.1f} MB", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args == ["--all"]:
        args = sorted(str(p) for p in (ROOT / "sources").glob("*.json") if not p.name.startswith("_"))
    failed = []
    for c in args:
        try:
            build(c)
        except SystemExit as e:
            failed.append((c, str(e)))
            print(f"✗ {c}: {e}", flush=True)
        except Exception as e:
            failed.append((c, repr(e)))
            print(f"✗ {c}: {e!r}\n{traceback.format_exc(limit=2)}", flush=True)
    if failed:
        sys.exit(1)
