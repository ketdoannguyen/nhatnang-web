@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Tao kho GitHub rong truoc (Private, KHONG tick README), roi dan dia chi vao day.
set /p REPO=Dia chi kho (vd https://github.com/ten-ban/nhatnang-web.git): 
git init -b main
git add -A
git commit -m "Trang Nhat Nang: 14 bai, anh xem thu tren R2"
git remote remove origin 2>nul
git remote add origin %REPO%
git push -u origin main
echo.
echo Xong buoc GitHub. Tu nay chi can nhap dup publish.bat moi khi co bai moi.
pause
