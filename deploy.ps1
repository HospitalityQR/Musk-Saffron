$ErrorActionPreference = "Stop"

$workDir = "d:\Desktop\Muska Saffron Video Qr"
$uploadedVideo = "C:\Users\Hp\.gemini\antigravity\brain\06d18e08-67d7-4497-9f6b-9e855096adbd\.user_uploaded\media_1797574523720_b0ace3a2.mp4"
$repoUrl = "https://github.com/HospitalityQR/Musk-Saffron.git"
$liveUrl = "https://hospitalityqr.github.io/Musk-Saffron/"

Set-Location $workDir

if (-not (Test-Path (Join-Path $workDir "video.mp4"))) {
    Write-Host "`n[1/5] Copying uploaded video..." -ForegroundColor Cyan
    Copy-Item -Path $uploadedVideo -Destination (Join-Path $workDir "video.mp4") -Force
} else {
    Write-Host "`n[1/5] video.mp4 already present." -ForegroundColor Cyan
}

if (-not (Test-Path (Join-Path $workDir "qr_code.png"))) {
    Write-Host "[2/5] Checking Python dependencies..." -ForegroundColor Cyan
    $ErrorActionPreference = "Continue"
    python -c "import qrcode, PIL, numpy, cv2" *> $null
    if ($LASTEXITCODE -ne 0) {
        pip install qrcode pillow numpy opencv-python
    }
    $ErrorActionPreference = "Stop"

    Write-Host "[3/5] Generating logo, poster & center-logo QR code..." -ForegroundColor Cyan
    python generate_qr.py
    if ($LASTEXITCODE -ne 0) { throw "generate_qr.py failed." }
} else {
    Write-Host "[2/5] & [3/5] qr_code.png and logo already generated." -ForegroundColor Cyan
}

Write-Host "[4/5] Syncing & pushing to GitHub ($repoUrl)..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $workDir ".git"))) {
    git init
    git branch -M main
    git remote add origin $repoUrl
}

git config http.postBuffer 524288000
if (-not (git config user.name)) { git config user.name "HospitalityQR" }
if (-not (git config user.email)) { git config user.email "namangarg620@gmail.com" }

$ErrorActionPreference = "Continue"
git fetch origin main *> $null
if ($LASTEXITCODE -eq 0) {
    git pull origin main --allow-unrelated-histories --no-edit *> $null
}
$ErrorActionPreference = "Stop"

git add index.html generate_qr.py deploy.ps1 video.mp4 poster.jpg logo_with_gold_rim.png qr_code.png qr_card_printable.png
$pending = git status --porcelain
if ($pending) {
    git commit -m "Deploy Musk Saffron video landing page and center-logo QR code"
    if ($LASTEXITCODE -ne 0) { throw "git commit failed." }
} else {
    Write-Host "Everything already committed locally. Pushing to origin main..." -ForegroundColor Cyan
}

git push -u origin main
if ($LASTEXITCODE -ne 0) { throw "git push failed. Check GitHub login or repo URL." }

Write-Host "[5/5] Enabling GitHub Pages (if gh CLI is signed in)..." -ForegroundColor Cyan
$ErrorActionPreference = "Continue"
if (Get-Command gh -ErrorAction SilentlyContinue) {
    gh api -X POST "repos/HospitalityQR/Musk-Saffron/pages" -f "source[branch]=main" -f "source[path]=/" *> $null
    if ($LASTEXITCODE -ne 0) {
        gh api -X PUT "repos/HospitalityQR/Musk-Saffron/pages" -f "source[branch]=main" -f "source[path]=/" *> $null
    }
}
$ErrorActionPreference = "Stop"

Write-Host "`n=============================================" -ForegroundColor Green
Write-Host "DONE! QR & Live Page Ready:" -ForegroundColor Green
Write-Host "  Live URL   : $liveUrl" -ForegroundColor Yellow
Write-Host "  QR Image   : $workDir\qr_code.png" -ForegroundColor Yellow
Write-Host "  Print Card : $workDir\qr_card_printable.png" -ForegroundColor Yellow
Write-Host "  If Pages wasn't enabled automatically, enable it once at:" -ForegroundColor Cyan
Write-Host "  https://github.com/HospitalityQR/Musk-Saffron/settings/pages (Branch: main / root)" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Green

Start-Process (Join-Path $workDir "qr_code.png")
Start-Process $liveUrl
