"""Tạo ảnh dấu chìm trong suốt bằng đúng phông thương hiệu (render qua Chromium).
Chạy: python3 tools/make_watermark.py "Nhặt Nắng" "Zalo 0773 314 025"
Kết quả: tools/wm_tile.png (ô lặp cho ảnh), tools/wm_video.png (lớp phủ 1280x720 cho video), tools/wm_badge.png (nhãn góc ảnh)."""
import sys, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
brand = sys.argv[1] if len(sys.argv) > 1 else "Nhặt Nắng"
contact = sys.argv[2] if len(sys.argv) > 2 else "Zalo 0773 314 025"
css = (ROOT / "site/assets/css/fonts.css").read_text().replace("../fonts/", (ROOT / "site/assets/fonts").as_uri() + "/")
def page(w, h, body, extra=""):
    return f"""<!doctype html><meta charset=utf-8><style>{css}
    html,body{{margin:0;background:transparent;width:{w}px;height:{h}px;overflow:hidden}}
    .t{{font:800 30px Lexend,sans-serif;color:#fff;white-space:nowrap;letter-spacing:.02em;
        text-shadow:0 0 2px rgba(10,16,60,.55),0 1px 6px rgba(10,16,60,.35)}}
    .t small{{font:600 19px 'Be Vietnam Pro',sans-serif;margin-left:12px;opacity:.95}}{extra}</style>{body}"""
tile = page(620, 330, f"""<div style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%) rotate(-22deg)">
  <div class=t>☀ {brand}<small>{contact}</small></div></div>""")
row = "".join(f'<div class=t style="margin:0 46px">☀ {brand}<small>{contact}</small></div>' for _ in range(4))
video = page(1280, 720, f"""<div style="position:absolute;inset:-300px;display:flex;flex-direction:column;justify-content:space-around;transform:rotate(-22deg)">
  {''.join(f'<div style="display:flex;margin-left:{-260 if i%2 else 0}px">{row}</div>' for i in range(6))}</div>
  <div style="position:absolute;right:22px;bottom:18px;padding:7px 16px;border-radius:99px;background:rgba(12,20,64,.72);font:700 20px Lexend,sans-serif;color:#FFC42E;opacity:1">☀ {brand} · bản xem thử · {contact}</div>""",
  ".t{opacity:.17}")
badge = page(430, 44, f"""<div style="position:absolute;right:0;bottom:0;padding:6px 15px;border-radius:99px;background:rgba(12,20,64,.74);font:700 17px Lexend,sans-serif;color:#FFC42E;white-space:nowrap">☀ {brand} · bản xem thử</div>""")
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, html, (w, h) in (("wm_tile.png", tile, (620, 330)), ("wm_video.png", video, (1280, 720)), ("wm_badge.png", badge, (430, 44))):
        f = ROOT / "tools" / ("_" + name + ".html"); f.write_text(html, encoding="utf-8")   # mở qua file:// để nạp được phông
        pg = b.new_page(viewport={"width": w, "height": h}); pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(ROOT / "tools" / name), omit_background=True); f.unlink()
    b.close()
print("ok")
