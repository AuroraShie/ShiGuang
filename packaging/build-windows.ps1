param(
    [string]$Python = 'D:\python3.13\python.exe',
    [string]$OutputRoot = 'E:\DS\python\拾光_打包整理\03_最新构建'
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if (!(Test-Path -LiteralPath $Python -PathType Leaf)) { throw '找不到 Python，请通过 -Python 参数指定 Python 3.13 的路径。' }
$version = & $Python -c 'import sys; print("%d.%d" % sys.version_info[:2])'
if ($LASTEXITCODE -ne 0 -or $version -ne '3.13') { throw '需要 Python 3.13。' }
New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
$run = Join-Path $OutputRoot ([DateTime]::Now.ToString('yyyyMMdd-HHmmss-fff'))
if (Test-Path -LiteralPath $run) { throw '输出目录已存在，停止以免覆盖。' }
$src = Join-Path $run 'source'
$pkg = Join-Path $src 'shiguang'
New-Item -ItemType Directory -Path $pkg -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $project 'main.py') -Destination $src
Get-ChildItem -LiteralPath (Join-Path $project 'shiguang') -Filter '*.py' -File | Copy-Item -Destination $pkg
Copy-Item -LiteralPath (Join-Path $project 'shiguang\assets') -Destination $pkg -Recurse
$services = Join-Path $pkg 'services.py'
$content = Get-Content -LiteralPath $services -Raw -Encoding UTF8
$old = 'ROOT = Path(__file__).resolve().parent.parent'
$new = "ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent"
if (!$content.Contains($old) -or !$content.Contains('import hashlib')) { throw '源码数据路径与预期不符，停止构建以避免生成错误版本。' }
$content = $content.Replace('import hashlib', "import sys`nimport hashlib").Replace($old, $new)
Set-Content -LiteralPath $services -Value $content -Encoding UTF8 -NoNewline
$venv = Join-Path $run 'venv'
& $Python -m venv $venv
if ($LASTEXITCODE -ne 0) { throw '创建构建环境失败。' }
$venvPython = Join-Path $venv 'Scripts\python.exe'
& $venvPython -m pip install -r (Join-Path $PSScriptRoot 'requirements-build.txt')
if ($LASTEXITCODE -ne 0) { throw '安装构建依赖失败。' }
$spec = Join-Path $run 'spec'
New-Item -ItemType Directory -Path $spec -Force | Out-Null
$assets = (Join-Path $pkg 'assets') + ';shiguang/assets'
& $venvPython -m PyInstaller --noconfirm --onedir --windowed --name ShiGuang --add-data $assets --exclude-module PySide6 --exclude-module PyQt5 --exclude-module PySide2 --distpath (Join-Path $run 'dist') --workpath (Join-Path $run 'build') --specpath $spec (Join-Path $src 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller 构建失败。' }
Write-Host "打包完成：$(Join-Path $run 'dist\ShiGuang')"
Write-Host '请完整复制 ShiGuang 文件夹，保留 _internal；构建目录不包含原有个人数据。'
