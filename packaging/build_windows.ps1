param(
    [string]$Python = "python",
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvDir = Join-Path $Root ".venv-build"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

Write-Host "1. Tao venv build tai $VenvDir"
& $Python -m venv $VenvDir

Write-Host "2. Cai dependencies cho PyInstaller"
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $Root "requirements.txt")

Write-Host "3. PyInstaller CafeTLU-Server"
& $VenvPython -m PyInstaller --noconfirm --clean --distpath (Join-Path $Root "dist") --workpath (Join-Path $Root "build\server") (Join-Path $Root "packaging\cafe_server.spec")

Write-Host "4. PyInstaller CafeTLU desktop"
& $VenvPython -m PyInstaller --noconfirm --clean --distpath (Join-Path $Root "dist") --workpath (Join-Path $Root "build\desktop") (Join-Path $Root "desktop\cafe_tlu.spec")

$ServerExe = Join-Path $Root "dist\CafeTLU-Server.exe"
$DesktopExe = Join-Path $Root "dist\CafeTLU.exe"
foreach ($Exe in @($ServerExe, $DesktopExe)) {
    if (-not (Test-Path $Exe)) { throw "Khong tim thay $Exe sau khi build." }
}
Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root "dist\.env.example") -Force
Write-Host "5. Da build $ServerExe va $DesktopExe."

if ($SkipInstaller) {
    Write-Host "Bo qua Inno Setup vi -SkipInstaller."
    exit 0
}

$IsccCandidates = @(
    (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source,
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) }

if (-not $IsccCandidates) {
    Write-Host "Khong tim thay Inno Setup 6. Cac exe da build tai dist\. Cai Inno Setup 6 roi chay lai de ra bo cai."
    exit 0
}

$Iscc = $IsccCandidates[0]
Write-Host "6. Tao bo cai voi ISCC $Iscc"
& $Iscc (Join-Path $Root "packaging\installer.iss")
$Setup = Join-Path $Root "dist\installer\CafeTLU-Setup.exe"
if (Test-Path $Setup) { Write-Host "Hoan tat. Bo cai tai $Setup" }
