@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 1. Dua anh xem thu va trailer len Cloudflare R2 ===
powershell -ExecutionPolicy Bypass -File tools\upload_media.ps1 %1
if errorlevel 1 goto :err
echo === 2. Day ma nguon len GitHub (Cloudflare Pages tu cap nhat trang) ===
git rm -r --cached --ignore-unmatch -q .wrangler >nul 2>&1
git add -A
git commit -m "Cap nhat san pham %date% %time%"
git push
if errorlevel 1 goto :err
echo Xong. Khoang 1 phut sau mo https://nhatnang.ketdoannguyen.io.vn
pause
exit /b 0
:err
echo Co loi, xem dong bao loi o tren.
pause
exit /b 1
