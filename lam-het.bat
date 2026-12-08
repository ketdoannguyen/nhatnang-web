@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 1. Day ma nguon len GitHub: ketdoannguyen/nhatnang-web ===
if not exist .git (
  git init -b main
  git remote add origin https://github.com/ketdoannguyen/nhatnang-web.git
)
git config user.name >nul 2>&1 || git config user.name "Ket Doan Nguyen"
git config user.email >nul 2>&1 || git config user.email "ketdoannguyen.ai@gmail.com"
git add -A
git commit -m "Trang Nhat Nang: 14 bai, anh xem thu tren R2"
git push -u origin main
if errorlevel 1 goto :err
echo === 2. Dua anh xem thu va trailer len Cloudflare R2 ===
powershell -ExecutionPolicy Bypass -File tools\upload_media.ps1
if errorlevel 1 goto :err
echo.
echo XONG. Khoang 1-2 phut sau mo https://nhatnang.ketdoannguyen.io.vn
pause
exit /b 0
:err
echo Co loi, chup man hinh nay gui Claude.
pause
exit /b 1
