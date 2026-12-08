"""Tạo đường link riêng cho từng bài: site/bai/<id>/index.html.

Mỗi trang là khung của trang chủ kèm tiêu đề, mô tả, ảnh xem trước riêng (og:image) và NỘI DUNG THẬT của bài
viết sẵn trong HTML (tóm tắt, bộ sản phẩm, điểm nổi bật, vài ảnh xem thử) để Google đọc và xếp hạng theo tên bài;
dán link vào Zalo, Facebook hiện đúng ảnh bìa và tên bài. Người mở link thấy ngay trang bài đầy đủ (app.js nhận
địa chỉ /bai/<id>/ và dựng bài đó, không chuyển hướng). Kèm: ảnh xem trước 1200x630 (site/p/<id>/og.jpg), mã QR (site/bai/<id>/qr.svg),
site/sitemap.xml.
Chạy:  python tools/make_pages.py   (build_product.py tự gọi sau mỗi lần dựng bài)
"""
import html
import json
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
    <ul class="seo-list">{''.join(f'<li><a href="/bai/{_e(o["id"])}/">{_e(o["title"])}</a>, {_e(_meta(o))}</li>' for o in others)}</ul>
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
    has = lambda t: any(x.get("type") == t for x in p.get("parts", []))
    what = ", ".join(k for k in ["giáo án Word" if has("word") else "", "bài giảng điện tử" if has("slide") else "", "video AI" if has("video") else ""] if k)
    title = f"{p['title']} ({meta}): {what} | Nhặt Nắng" if meta else f"{p['title']}: {what} | Nhặt Nắng"
    ogtitle = p["title"] + (f" – {p['subject']} {p.get('grade', '').lower()}".rstrip() if p.get("subject") else "")
    desc = (p.get("summary") or "")[:280]
    s = tpl
    sub = lambda pat, rep_: re.sub(pat, lambda m: rep_, s, count=1, flags=re.S)
    s = sub(r'<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">')
    s = sub(r"<title>.*?</title>", f"<title>{_e(title)}</title>")
    s = sub(r'<meta name="claude:search"[^>]*>\n', "")
    s = sub(r'<meta name="description"[^>]*>', f'<meta name="description" content="{_e(desc)}">')
    s = sub(r'<meta property="og:title"[^>]*>', f'<meta property="og:type" content="article">\n<meta property="og:site_name" content="Nhặt Nắng">\n<meta property="og:locale" content="vi_VN">\n<meta property="og:title" content="{_e(ogtitle)}">')
    s = sub(r'<meta property="og:description"[^>]*>', f'<meta property="og:description" content="{_e(desc)}">')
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
        lst = '<ul class="seo-list">' + "".join(f'<li><a href="bai/{_e(p["id"])}/">{_e(p["title"])}</a>, {_e(_meta(p))}</li>' for p in db["products"]) + "</ul>"
        s = re.sub(r"<!--bai-->.*?<!--/bai-->", lambda m: "<!--bai-->" + lst + "<!--/bai-->", s, count=1, flags=re.S)
    idx.write_text(s, encoding="utf-8")


def main():
    db = json.loads((SITE / "data" / "products.json").read_text(encoding="utf-8"))
    stamp_assets(db)
    tpl = (SITE / "index.html").read_text(encoding="utf-8")
    urls = [BASE + "/"]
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
    sm += [f"  <url><loc>{u}</loc><lastmod>{db.get('updated', '')}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"✓ {len(db['products'])} trang bài, sitemap {len(urls)} địa chỉ")


if __name__ == "__main__":
    main()
