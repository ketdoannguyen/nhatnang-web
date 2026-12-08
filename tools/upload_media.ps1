# Đưa ảnh xem thử và trailer (site\p) lên Cloudflare R2, bucket nhatnang-media.
# Chỉ tải những tệp mới hoặc đã đổi (so mã băm với tmp\r2_manifest.json), nên chạy lại nhiều lần vẫn nhanh.
# Cách chạy:  powershell -ExecutionPolicy Bypass -File tools\upload_media.ps1            (toàn bộ)
#             powershell -ExecutionPolicy Bypass -File tools\upload_media.ps1 ngu-van-6-co-to   (một bài)
param([string]$Only = "")
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$Src = Join-Path $Root "site\p"
$Bucket = "nhatnang-media"
$Manifest = Join-Path $Root "tmp\r2_manifest.json"
New-Item -ItemType Directory -Force -Path (Join-Path $Root "tmp") | Out-Null
$done = @{}
if (Test-Path $Manifest) { (Get-Content $Manifest -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $done[$_.Name] = $_.Value } }
# Wrangler cai rieng vao %LOCALAPPDATA%\nhatnang-wrangler (khong dung ban cai chung de tranh loi tep bi khoa EBUSY)
$WDir = Join-Path $env:LOCALAPPDATA "nhatnang-wrangler"
$WJs = Join-Path $WDir "node_modules\wrangler\bin\wrangler.js"
if (-not (Test-Path $WJs)) {
  Write-Host "Cai wrangler lan dau (1-2 phut)..."
  New-Item -ItemType Directory -Force -Path $WDir | Out-Null
  for ($i = 1; $i -le 3 -and -not (Test-Path $WJs); $i++) {
    npm install wrangler@4 --prefix "$WDir" --no-audit --no-fund --ignore-scripts --loglevel=error
    if (-not (Test-Path $WJs)) { Start-Sleep -Seconds 5 }
  }
  if (-not (Test-Path $WJs)) { throw "Khong cai duoc wrangler" }
}
function wrangler { & node "$WJs" @args }
$who = (wrangler whoami 2>&1 | Out-String)
if ($who -match "not authenticated|You are not logged in") { Write-Host "Dang nhap Cloudflare (trinh duyet se mo, bam Allow)..."; wrangler login }
$env:WRANGLER_JS = $WJs
node (Join-Path $PSScriptRoot "upload_media.mjs") $Only
if ($LASTEXITCODE -ne 0) { exit 1 }
