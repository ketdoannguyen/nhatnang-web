"""Tạo đường link riêng cho từng bài: site/bai/<id>/index.html.

Mỗi trang là khung của trang chủ kèm tiêu đề, mô tả, ảnh xem trước riêng (og:image) và NỘI DUNG THẬT của bài
viết sẵn trong HTML (tóm tắt, bộ sản phẩm, điểm nổi bật, vài ảnh xem thử) để Google đọc và xếp hạng theo tên bài;
dán link vào Zalo, Facebook hiện đúng ảnh bìa và tên bài. Người mở link thấy ngay trang bài đầy đủ (app.js nhận
địa chỉ /bai/<id>/ và dựng bài đó, không chuyển hướng). Kèm: ảnh xem trước 1200x630 (site/p/<id>/og.jpg), mã QR (site/bai/<id>/qr.svg),
site/sitemap.xml.
Chạy:  python tools/make_pages.py   (build_product.py tự gọi sau mỗi lần dựng bài)
"""
import datetime
import hashlib
import html
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = "https://nhatnang.ketdoannguyen.io.vn"
MEDIA = "https://media-nhatnang.ketdoannguyen.io.vn"

ZALO = "https://zalo.me/0773314025"


def _e(x):
    return html.escape(str(x or ""), quote=True)


def _meta(p):
    return ", ".join(x for x in [f"{p.get('subject', '')} {p.get('grade', '').lower()}".strip(), p.get("book"), p.get("lesson")] if x)


def _part_line(x):
    t = x.get("type")
    if t == "video":
        return f"{x.get('label', 'Video')}, dài {x.get('total', '')}. Xem thử {x.get('seconds', 30)} giây đầu."
    if t in ("slide", "word", "doc"):
        return f"{x.get('label', '')}: {x.get('total', '')} {x.get('unit', '')}. Xem thử {x.get('shown', '')} {x.get('unit', '')} đầu."
    return x.get("label", "")


def _img(src, alt):
    """Thẻ ảnh trỏ thẳng tới kho ảnh (R2), có sẵn chiều rộng/cao để trang không giật."""
    f = SITE / src
    wh = ""
    if f.exists():
        with Image.open(f) as im:
            wh = f' width="{im.width}" height="{im.height}"'
    return f'<img src="{MEDIA}/{src}" alt="{_e(alt)}" loading="lazy"{wh}>'


# ---- Tiêu đề và mô tả theo cách thầy cô hay gõ tìm: "giáo án <bài> <môn> <lớp> <bộ sách>" ----
BOOK_SHORT = {"Kết nối tri thức": "KNTT", "Chân trời sáng tạo": "CTST", "Cánh diều": "Cánh diều"}
STD_KINDS = ("Dự giờ", "Hội giảng", "Thao giảng")


def _grade_n(p):
    m = re.search(r"\d+", p.get("grade") or "")
    return m.group(0) if m else ""


def _has(p, *types):
    return any(x.get("type") in types for x in p.get("parts", []))


def clean_cut(text, limit):
    """Cắt ở cuối câu hoặc ranh giới từ, không cắt giữa chữ."""
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    head = text[:limit]
    end = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    if end >= limit * 0.6:
        return head[:end + 1]
    return head[:head.rfind(" ")].rstrip(",;:–- ") + "…"


def seo_kinds(p):
    ks = [k for k in (p.get("kinds") or []) if k][:2]
    if not ks:
        return ""
    tiet = "tiết " if all(k in STD_KINDS for k in ks) else ""
    return "cho " + tiet + ", ".join(k.lower() for k in ks)


def _lead(p):
    return "Giáo án" if _has(p, "word", "doc") else "Bài giảng điện tử" if _has(p, "slide") else "Video AI"


def _have(p):
    """Các phần có trong bài, trừ phần đã nằm sẵn trong tên loại ở đầu tiêu đề."""
    lead = _lead(p)
    items = [("Word", _has(p, "word", "doc")), ("slide", _has(p, "slide")), ("video AI", _has(p, "video"))]
    return [n for n, ok in items if ok and not (lead == "Bài giảng điện tử" and n == "slide") and not (lead == "Video AI" and n == "video AI")]


def seo_title(p):
    """Mở đầu bằng loại tài liệu + tên bài + môn + lớp + bộ sách (đúng cụm tìm kiếm), kèm phần có trong bài và dịp dùng."""
    book = BOOK_SHORT.get(p.get("book") or "", p.get("book") or "")
    subj = " ".join(x for x in [p.get("subject") or "", _grade_n(p)] if x)
    core = " ".join(x for x in [_lead(p), p["title"], subj, book] if x)
    rest = ", ".join(_have(p))
    kinds = seo_kinds(p)

    def build(with_rest, with_kinds):
        t = core
        if with_rest and rest:
            t += " – " + rest + (" " + kinds if with_kinds and kinds else "")
        elif with_kinds and kinds:
            t += " " + kinds
        return t + " | Nhặt Nắng"

    full = build(True, True)
    if len(full) > 100:          # quá dài: bỏ "cho tiết ...", rồi bỏ cả phần có trong bài
        full = build(True, False)
    if len(full) > 100:
        full = build(False, False)
    return full


def seo_desc(p):
    """Câu mở đầu có đủ từ khóa (loại tài liệu + bài + môn + lớp + bộ sách), tiếp theo là phần tóm tắt hấp dẫn của bài."""
    meta = _meta(p)
    parts = [n for n, ok in (("slide", _has(p, "slide")), ("Word", _has(p, "word", "doc")), ("video AI", _has(p, "video"))) if ok]
    lead = f"{_lead(p)} {p['title']}" + (f" – {meta}" if meta else "") + "."
    if len(parts) > 1:
        lead += " Gồm " + ", ".join(parts) + "."
    return clean_cut(f"{lead} {p.get('summary') or ''}", 300)


def lastmod_map(db, today=None):
    """Ngày sửa của từng bài: chỉ đổi khi nội dung bài (hoặc tiêu đề, mô tả) đổi, để Google biết bài nào mới.
    Lưu ở site/data/lastmod.json (công cụ tự ghi)."""
    f = SITE / "data" / "lastmod.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    today = today or datetime.date.today().isoformat()
    new = {}
    for p in db["products"]:
        h = hashlib.sha1((json.dumps(p, sort_keys=True, ensure_ascii=False) + seo_title(p) + seo_desc(p)).encode("utf-8")).hexdigest()[:12]
        prev = old.get(p["id"], {})
        new[p["id"]] = {"hash": h, "date": prev["date"] if prev.get("hash") == h else today}
    f.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {k: v["date"] for k, v in new.items()}



def anchor_li(p, prefix=""):
    """Một dòng link nội bộ: chữ của link là cụm tìm kiếm ("Giáo án Cô Tô Ngữ văn 6"), phần sau là bộ sách và tiết."""
    subj = " ".join(x for x in [p.get("subject") or "", _grade_n(p)] if x)
    text = " ".join(x for x in [_lead(p), p["title"], subj] if x)
    rest = ", ".join(x for x in [p.get("book"), p.get("lesson")] if x)
    return f'<li><a href="{prefix}bai/{_e(p["id"])}/">{_e(text)}</a>{", " + _e(rest) if rest else ""}</li>'


def seo_block(p, db):
    """Nội dung thật của một bài, viết sẵn trong HTML: tóm tắt, bộ sản phẩm, điểm nổi bật, vài ảnh xem thử, link bài khác.
    Máy tìm kiếm đọc được ngay; trên trình duyệt, app.js thay khối này bằng trang bài đầy đủ."""
    name = f"{p['title']}, {_meta(p)}" if _meta(p) else p["title"]
    imgs = []
    for x in p.get("parts", []):
        if x.get("type") == "slide":
            imgs += [_img(s, f"Slide {i + 1} bài giảng điện tử {name}") for i, s in enumerate(x.get("pages", [])[:3])]
        elif x.get("type") in ("word", "doc"):
            imgs += [_img(s, f"Trang {i + 1} giáo án Word {name}") for i, s in enumerate(x.get("pages", [])[:1])]
        elif x.get("type") == "video" and x.get("poster"):
            imgs.append(_img(x["poster"], f"Video AI {x.get('label', '')} của bài {name}"))
    others = [o for o in db["products"] if o["id"] != p["id"]]
    bg = (p.get("hero") or {}).get("bg") or p.get("cover")
    return f"""<article class="pv pv-seo">
  <section class="pv-hero"><div class="pv-bg" style="background-image:url('{MEDIA}/{_e(bg)}')"></div><div class="wrap">
    <a class="back" href="/#kho">Tất cả sản phẩm</a>
    <p class="pv-meta">{_e(_meta(p))}</p>
    <h1>{_e(p['title'])}</h1>
    {f'<p class="pv-concept script">{_e(p["concept"])}</p>' if p.get('concept') else ''}
    <p class="pv-sum">{_e(p.get('summary'))}</p>
    <div class="cta"><a class="btn b-sun" href="{ZALO}" target="_blank" rel="noopener">Nhận báo giá qua Zalo</a></div>
    <p class="pv-code">Mã bài<b>{_e(p.get('code'))}</b></p>
  </div></section>
  <div class="seo-bg"><div class="wrap">
    <h2>Bộ sản phẩm gồm</h2>
    <ul>{''.join(f'<li>{_e(_part_line(x))}</li>' for x in p.get('parts', []))}</ul>
    <p>Bài có sẵn để mua. Muốn sửa hoặc thêm theo ý thầy cô, Nhặt Nắng hỗ trợ. Nhắn Zalo 0773 314 025 kèm mã {_e(p.get('code'))}.</p>
    {'<h2>Điểm nổi bật</h2><ul>' + ''.join(f'<li>{_e(h)}</li>' for h in p['highlights']) + '</ul>' if p.get('highlights') else ''}
    {'<h2>Xem thử</h2><div class="seo-imgs">' + ''.join(imgs) + '</div>' if imgs else ''}
    <h2>Bài khác của Nhặt Nắng</h2>
    <ul class="seo-list">{''.join(anchor_li(o, "/") for o in others)}</ul>
  </div></div>
</article>"""


def lesson_ld(p, url, img):
    kinds = [k for k in ["Giáo án Word" if any(x.get("type") in ("word", "doc") for x in p.get("parts", [])) else "",
                         "Bài giảng điện tử" if any(x.get("type") == "slide" for x in p.get("parts", [])) else "",
                         "Video AI" if any(x.get("type") == "video" for x in p.get("parts", [])) else ""] if k]
    return [
        {"@context": "https://schema.org", "@type": "LearningResource", "name": p["title"], "description": p.get("summary", ""), "url": url, "image": img,
         "inLanguage": "vi", "learningResourceType": kinds, "educationalLevel": p.get("grade") or p.get("level") or "", "about": p.get("subject") or "",
         "teaches": p.get("lesson") or "", "provider": {"@type": "Organization", "name": "Nhặt Nắng", "url": BASE + "/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Nhặt Nắng", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Sản phẩm có sẵn", "item": BASE + "/#kho"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
    ]


def lesson_page(tpl, p, db):
    """Trang /bai/<id>/ = khung trang chủ + đầu trang riêng của bài + nội dung bài viết sẵn. app.js thấy địa chỉ /bai/<id>/ thì mở đúng bài."""
    import re
    pid = p["id"]
    url = f"{BASE}/bai/{pid}/"
    img = f"{MEDIA}/p/{pid}/og.jpg"
    meta = _meta(p)
    title = seo_title(p)
    ogtitle = p["title"] + (f" – {p['subject']} {p.get('grade', '').lower()}".rstrip() if p.get("subject") else "")
    desc = seo_desc(p)
    ogdesc = clean_cut(p.get("summary") or "", 300)
    s = tpl
    sub = lambda pat, rep_: re.sub(pat, lambda m: rep_, s, count=1, flags=re.S)
    s = sub(r'<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">')
    s = sub(r"<title>.*?</title>", f"<title>{_e(title)}</title>")
    s = sub(r'<meta name="claude:search"[^>]*>\n', "")
    s = sub(r'<meta name="description"[^>]*>', f'<meta name="description" content="{_e(desc)}">')
    s = sub(r'<meta property="og:title"[^>]*>', f'<meta property="og:type" content="article">\n<meta property="og:site_name" content="Nhặt Nắng">\n<meta property="og:locale" content="vi_VN">\n<meta property="og:title" content="{_e(ogtitle)}">')
    s = sub(r'<meta property="og:description"[^>]*>', f'<meta property="og:description" content="{_e(ogdesc)}">')
    s = sub(r'<meta property="og:image"[^>]*>', f'<meta property="og:image" content="{img}">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">')
    s = sub(r'<meta property="og:url"[^>]*>', f'<meta property="og:url" content="{url}">')
    s = sub(r'<link rel="canonical"[^>]*>', f'<link rel="canonical" href="{url}">')
    s = sub(r"<!--ld-->.*?<!--/ld-->", '<script type="application/ld+json">' + json.dumps(lesson_ld(p, url, img), ensure_ascii=False) + "</script>")
    s = sub(r"<body>", '<body class="pv-on">')
    s = sub(r'<header class="nav" id="nav">', '<header class="nav solid" id="nav">')
    s = sub(r'<div id="home">.*?</div><!-- /home -->', '<div id="home" hidden></div>')   # trang bài không mang nội dung trang chủ (tránh trùng lặp)
    s = sub(r'<div id="product" hidden></div>', '<div id="product">' + seo_block(p, db) + "</div>")
    assert 'id="home" hidden' in s and "pv-seo" in s and '<base href="/">' in s, "khung index.html đã đổi, cần sửa lesson_page()"
    return s


def og_image(pid):
    """Ảnh 1200x630 từ ảnh bìa: đặt khung 16:9 giữa nền xanh đậm của thương hiệu."""
    src = SITE / "p" / pid / "cover.webp"
    if not src.exists():
        return False
    cov = Image.open(src).convert("RGB")
    h = 630
    w = round(h * cov.width / cov.height)
    if w > 1200:
        w, h = 1200, round(1200 * cov.height / cov.width)
    cov = cov.resize((w, h), Image.LANCZOS)
    can = Image.new("RGB", (1200, 630), (22, 32, 92))
    can.paste(cov, ((1200 - w) // 2, (630 - h) // 2))
    can.save(SITE / "p" / pid / "og.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    return True


def qr_svg(url, dst):
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2)
    img.save(str(dst))


def stamp_assets(db=None):
    """Gắn mã phiên bản (?v=<băm nội dung>) vào link CSS/JS trong index.html: mỗi lần sửa giao diện,
    trình duyệt tải đúng tệp mới thay vì dùng bản cũ còn lưu trong máy (tránh trang vỡ vì HTML mới + CSS cũ)."""
    import hashlib
    import re
    idx = SITE / "index.html"
    s = idx.read_text(encoding="utf-8")
    for rel in ("assets/css/fonts.css", "assets/css/site.css", "assets/js/app.js"):
        v = hashlib.sha1((SITE / rel).read_bytes()).hexdigest()[:10]
        s = re.sub(re.escape(rel) + r'(\?v=[0-9a-f]+)?"', f'{rel}?v={v}"', s)
    if db:   # danh sách link bài viết sẵn trong HTML (máy tìm kiếm lần theo; app.js thay bằng thẻ bài khi tải xong)
        lst = '<ul class="seo-list">' + "".join(anchor_li(p) for p in db["products"]) + "</ul>"
        s = re.sub(r"<!--bai-->.*?<!--/bai-->", lambda m: "<!--bai-->" + lst + "<!--/bai-->", s, count=1, flags=re.S)
    idx.write_text(s, encoding="utf-8")


def main():
    db = json.loads((SITE / "data" / "products.json").read_text(encoding="utf-8"))
    stamp_assets(db)
    tpl = (SITE / "index.html").read_text(encoding="utf-8")
    urls = [BASE + "/"]
    lm = lastmod_map(db)
    for p in db["products"]:
        pid = p["id"]
        og_image(pid)
        d = SITE / "bai" / pid
        d.mkdir(parents=True, exist_ok=True)
        url = f"{BASE}/bai/{pid}/"
        (d / "index.html").write_text(lesson_page(tpl, p, db), encoding="utf-8")
        try:
            qr_svg(url, d / "qr.svg")
        except ImportError:
            print("  (thiếu thư viện qrcode: pip install qrcode)")
        urls.append(url)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm.append(f"  <url><loc>{urls[0]}</loc><lastmod>{db.get('updated', '')}</lastmod></url>")
    sm += [f"  <url><loc>{BASE}/bai/{p['id']}/</loc><lastmod>{lm[p['id']]}</lastmod></url>" for p in db["products"]]
    sm.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"✓ {len(db['products'])} trang bài, sitemap {len(urls)} địa chỉ")


if __name__ == "__main__":
    main()
