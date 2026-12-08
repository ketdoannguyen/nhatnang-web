@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 1. Dua anh xem thu va trailer len Cloudflare R2 ===
powershell -ExecutionPolicy Bypass -File tools\upload_media.ps1 %1
if errorlevel 1 goto :err
echo === 2. Day ma nguon len GitHub (Cloudflare Pages tu cap nhat trang) ===
rem Thu muc nay la ban goc: dat moc theo ban tren GitHub roi ghi de bang dung noi dung trong may (khong bao gio xung dot)
git fetch -q origin main
git reset -q --soft origin/main
git rm -r --cached --ignore-unmatch -q .wrangler >nul 2>&1
git add -A
git commit -q -m "Cap nhat san pham %date% %time%"
git push origin HEAD:main
if errorlevel 1 goto :err
echo Xong. Khoang 1 phut sau mo https://nhatnang.ketdoannguyen.io.vn
pause
exit /b 0
:err
echo Co loi, xem dong bao loi o tren.
pause
exit /b 1
