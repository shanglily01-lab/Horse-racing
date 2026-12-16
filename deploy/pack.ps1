# 在 Windows 上把项目打成可上传的压缩包。
# 用法: powershell -ExecutionPolicy Bypass -File deploy\pack.ps1

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$parent = Split-Path $root -Parent
$name = Split-Path $root -Leaf
$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$archive = Join-Path $dist "horse-racing-deploy.tar.gz"
if (Test-Path $archive) {
    Remove-Item $archive -Force
}

$tar = Join-Path $env:SystemRoot "System32\tar.exe"
if (-not (Test-Path $tar)) {
    throw "找不到 tar.exe"
}

& $tar -czf $archive `
    '--exclude=.git' `
    '--exclude=.cursor' `
    '--exclude=__pycache__' `
    '--exclude=venv' `
    '--exclude=.env' `
    '--exclude=*.sqlite-wal' `
    '--exclude=*.sqlite-shm' `
    '--exclude=dist' `
    '--exclude=*.pyc' `
    -C $parent $name

$item = Get-Item $archive
$sizeMb = [math]::Round($item.Length / 1MB, 1)
Write-Host ""
Write-Host "已打包: $archive ($sizeMb MB)"
Write-Host ""
Write-Host "上传到 Amazon Linux（把 IP 换成实例公网地址）:"
Write-Host "  scp `"$archive`" ec2-user@服务器IP:/tmp/horse-racing-deploy.tar.gz"
Write-Host ""
Write-Host "在服务器上执行:"
Write-Host "  tar -xzf /tmp/horse-racing-deploy.tar.gz -C /tmp"
Write-Host "  sudo bash /tmp/horse-racing/deploy/install.sh"
Write-Host ""
Write-Host 'Security group: allow TCP 80 and 443.'
Write-Host 'racing.sqlite is included. Create .env on the server yourself.'
