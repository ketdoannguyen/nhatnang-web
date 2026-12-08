/**
 * Nhặt Nắng — lưu thông tin khách và lượt bấm từ trang web vào Google Sheet.
 *
 * Cách cài (làm một lần, khoảng 3 phút):
 * 1. Vào script.google.com → Dự án mới (hoặc Tiện ích mở rộng → Apps Script trong Sheet).
 * 2. Xoá hết mã có sẵn, dán toàn bộ tệp này vào, đặt SHEET_ID là mã của Sheet, bấm Lưu.
 * 3. Bấm Triển khai → Triển khai mới → Loại: Ứng dụng web.
 *    - Thực thi với tư cách: Tôi
 *    - Người có quyền truy cập: Bất kỳ ai
 *    Bấm Triển khai, cấp quyền, rồi sao chép "URL ứng dụng web" (dạng https://script.google.com/macros/s/…/exec).
 * 4. Gửi URL đó cho Claude (hoặc dán vào CONFIG.leadEndpoint trong site/assets/js/app.js).
 *
 * Trang web gửi 2 loại dữ liệu:
 *  - event = "lead": khách điền form → ghi vào trang "Khách hỏi mua" và gửi email báo cho chủ Sheet.
 *  - các event khác (view_product, quick_view, zalo_click, trailer_play) → ghi vào trang "Lượt xem".
 */
const SHEET_ID = '1jhbbP_pI2_CGu18s0RQtuUw2Yj2lgaXXFiKbNk8UdCQ';   // Google Sheet "Nhặt Nắng - Khách hỏi mua"
const NOTIFY_EMAIL = '';          // để trống = gửi về email của chủ Sheet
const LEADS = 'Khách hỏi mua';
const EVENTS = 'Lượt xem';
const LEAD_HEAD = ['Thời gian', 'Tên', 'Zalo', 'Mã bài', 'Tên bài', 'Nhu cầu', 'Ngày dạy', 'Ghi chú', 'Đồng ý liên hệ', 'Trang', 'Trạng thái'];
const EVENT_HEAD = ['Thời gian', 'Sự kiện', 'Mã bài', 'Trang'];

function sheet_(name, head) {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(head);
    sh.getRange(1, 1, 1, head.length).setFontWeight('bold').setBackground('#FFC42E');
    sh.setFrozenRows(1);
  }
  return sh;
}
const clean_ = v => String(v == null ? '' : v).slice(0, 500).replace(/^[=+\-@]/, "'$&");   // chặn công thức chèn vào ô

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.tryLock(10000);
  try {
    const d = JSON.parse(e.postData.contents || '{}');
    const at = new Date();
    if (d.event === 'lead') {
      if (!d.ten || !d.zalo) return out_({ ok: false });
      sheet_(LEADS, LEAD_HEAD).appendRow([at, d.ten, d.zalo, d.code, d.bai, d.nhucau, d.ngayday, d.ghichu, d.dongy, d.page, 'Mới'].map((v, i) => i ? clean_(v) : v));
      const to = NOTIFY_EMAIL || Session.getEffectiveUser().getEmail();
      if (to) MailApp.sendEmail(to, `Nhặt Nắng: khách mới ${clean_(d.ten)} (${clean_(d.zalo)})`,
        `Tên: ${d.ten}\nZalo: ${d.zalo}\nBài: ${d.bai || 'chưa chọn'} ${d.code ? '(' + d.code + ')' : ''}\nNhu cầu: ${d.nhucau}\nNgày dạy: ${d.ngayday || ''}\nGhi chú: ${d.ghichu || ''}`);
    } else if (d.event) {
      sheet_(EVENTS, EVENT_HEAD).appendRow([at, clean_(d.event), clean_(d.code), clean_(d.page)]);
    }
    return out_({ ok: true });
  } catch (err) {
    return out_({ ok: false });
  } finally {
    lock.releaseLock();
  }
}
function doGet() { return out_({ ok: true, app: 'Nhặt Nắng' }); }
function out_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

/** Chạy hàm này một lần trong trình soạn thảo (chọn capQuyen, bấm Chạy) để Google hỏi cấp quyền ghi Sheet và gửi mail.
 *  Chạy xong, Sheet có thêm một dòng "kiem_tra" ở tab Lượt xem và hộp thư nhận một mail thử. */
function capQuyen() {
  sheet_(EVENTS, EVENT_HEAD).appendRow([new Date(), 'kiem_tra', '', 'cap quyen']);
  const to = NOTIFY_EMAIL || Session.getEffectiveUser().getEmail();
  MailApp.sendEmail(to, 'Nhặt Nắng: đã nối Google Sheet', 'Form báo giá trên web sẽ lưu vào Sheet "Nhặt Nắng - Khách hỏi mua" và gửi mail báo về đây.');
}

/** Chạy một lần: đặt giờ Việt Nam cho Sheet và xoá các dòng kiểm tra (kiem_tra...) ở tab Lượt xem. */
function datGioVN() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  ss.setSpreadsheetTimeZone('Asia/Ho_Chi_Minh');
  const sh = ss.getSheetByName(EVENTS);
  if (!sh) return;
  const vals = sh.getDataRange().getValues();
  for (let r = vals.length; r >= 2; r--) if (String(vals[r - 1][1]).indexOf('kiem_tra') === 0) sh.deleteRow(r);
}
