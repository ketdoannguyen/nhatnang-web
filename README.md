# Web Nhặt Nắng

```
site/                    ← đưa nguyên thư mục này lên máy chủ (web tĩnh)
  index.html             khung trang: đầu trang, dịch vụ, bảng giá, quy trình, phản hồi, liên hệ
  assets/css/site.css    toàn bộ giao diện và chuyển động
  assets/css/fonts.css   phông chữ tự lưu (assets/fonts)
  assets/js/app.js       đọc dữ liệu, vẽ kho sản phẩm, trang sản phẩm, form, Zalo
  assets/img/            ảnh phản hồi, mã QR
  data/products.json     DANH SÁCH SẢN PHẨM (công cụ tự ghi, không sửa tay)
  p/<id>/                ảnh và clip XEM THỬ của từng sản phẩm (đã có dấu chìm)
sources/<ten>.json       mô tả một sản phẩm + đường dẫn file gốc (không lên web)
tools/build_product.py   tạo bộ xem thử và cập nhật products.json
tools/make_watermark.py  tạo lại dấu chìm khi đổi tên thương hiệu hoặc số Zalo
```

## Đăng một sản phẩm mới
1. Sao chép `sources/_mau.json`, điền thông tin và đường dẫn file gốc.
2. Chạy `python3 tools/build_product.py sources/<ten>.json`.
3. Mở web kiểm tra, rồi đưa thư mục `site/` lên máy chủ.

Quy tắc xem thử (đổi trong tệp sources): slide 8 slide đầu, giáo án 3 trang đầu, video 30 giây;
không phần nào vượt quá một nửa sản phẩm. File gốc không bao giờ được chép vào `site/`.
Mục `redact` thay thông tin riêng trong giáo án; `must_not_contain` là chốt chặn, còn sót là công cụ dừng lại.

## Mở rộng
- **Nhóm sản phẩm mới** (công cụ, khoá học...): thêm một dòng vào `categories` trong `products.json`, đặt `category` của sản phẩm theo id đó. Bộ lọc tự hiện.
- **Loại phần mới** trong một sản phẩm (ví dụ file PDF, công cụ chạy thử): thêm hàm `part_<loại>` vào `PART_BUILDERS` trong `tools/build_product.py` và một mục cùng tên trong `PARTS` ở `assets/js/app.js`.
- **Lưu thông tin người hỏi mua**: dán URL Google Apps Script vào `CONFIG.leadEndpoint` trong `app.js`. Khi đó form và mỗi lượt bấm Zalo, mở sản phẩm, phát trailer đều được ghi lại.
- **Đổi số Zalo**: sửa `CONFIG.zalo` trong `app.js`, các link `zalo.me` trong `index.html`, rồi chạy lại `make_watermark.py` và `build_product.py`.

## Lưu thông tin khách vào Google Sheet
- Sheet: "Nhặt Nắng - Khách hỏi mua" (Google Drive của ketdoannguyen.ai@gmail.com).
- Mã Apps Script: `tools/google-sheet.gs` (hướng dẫn cài ở đầu tệp). Dán URL ứng dụng web vào `CONFIG.leadEndpoint` trong `site/assets/js/app.js`.
- Trang "Khách hỏi mua": mỗi lần khách gửi form (kèm email báo). Trang "Lượt xem": lượt mở bài, xem nhanh, bấm Zalo, xem trailer.

## Video lớn
- Trong cấu hình phần video có thể thêm `"duration": <giây>` khi `file` chỉ là đoạn đầu đã cắt sẵn (ví dụ `tmp/heads/*.mp4`), để trang vẫn ghi đúng độ dài video gốc.

## Đưa trang lên mạng (GitHub + Cloudflare)
Cấu trúc lưu trữ:
- **GitHub** giữ mã nguồn: `site/` (trừ `site/p/`), `tools/`, `sources/`, README. Không có video, ảnh lớn, nên không bao giờ vượt giới hạn 100 MB.
- **Cloudflare R2**, bucket `nhatnang-media`, giữ toàn bộ `site/p/` (ảnh xem thử, trailer), phục vụ ở `https://media-nhatnang.ketdoannguyen.io.vn/p/...`. Trang tự lấy ảnh từ R2 khi chạy ở tên miền thật (`CONFIG.mediaBase` trong `app.js`).
- **Cloudflare Pages** nối với kho GitHub: mỗi lần `git push` là trang tự cập nhật. Thư mục xuất bản: `site`, không cần lệnh build. Tên miền: `nhatnang.ketdoannguyen.io.vn`.

Thêm một bài mới:
1. Viết `sources/<so>-<ten>.json`, chạy `python tools/build_product.py sources/<tệp>.json`.
2. Nhấp đúp `publish.bat` (hoặc `publish.bat <id-bài>` để chỉ tải ảnh của bài đó lên R2).
