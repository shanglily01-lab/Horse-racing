# 在 Windows 上把项目打成可上传的压缩包。
# 用法: powershell -ExecutionPolicy Bypass -File deploy\pack.ps1

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$parent = Split-Path $root -Parent
$name = Split-Path $root -Leaf
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$archive = Join-Path $dist "horse-racing-v2.1.tar.gz"
$tar = Join-Path $env:SystemRoot "System32\tar.exe"
if (-not (Test-Path $tar)) {
    throw "找不到 tar.exe"
}

$entries = @("assets","geoip","css","js","deploy","index.html","admin.html","requirements.txt",
    "accounts.py","ads.py","bots.py","db.py","engine.py","feedback.py","journal.py","mail.py","operations.py",
    "pay.py","promotions.py","rooms.py","server.py","slips.py","telegram.py","visits.py")
$files = $entries | ForEach-Object { "$name/$_" }
& $tar -czf $archive '--exclude=assets/race.gif' '--exclude=assets/race-640x360.*' -C $parent @files
if ($LASTEXITCODE -ne 0) { throw "打包失败" }
$item = Get-Item $archive
$sizeMb = [math]::Round($item.Length / 1MB, 1)
Write-Host ""
Write-Host "已打包: $archive ($sizeMb MB)"
Write-Host ""
Write-Host "上传到 Amazon Linux（把 IP 换成实例公网地址）:"
Write-Host "  scp `"$archive`" ec2-user@服务器IP:/tmp/horse-racing-v2.1.tar.gz"
Write-Host ""
Write-Host "在服务器上执行:"
Write-Host "  mkdir -p /tmp/racing-v2.1-release && tar -xzf /tmp/horse-racing-v2.1.tar.gz -C /tmp/racing-v2.1-release"
Write-Host "  sudo bash /tmp/racing-v2.1-release/$name/deploy/install.sh"
Write-Host ""
Write-Host 'Security group: allow TCP 80 and 443.'
Write-Host 'Database and .env excluded. Extract to an empty release directory.'
