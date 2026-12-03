# ติดตั้ง PoodPim (fork doyze: Typhoon + keyword boosting) จากโฟลเดอร์ที่แตก zip แล้ว บน Windows 10/11 64-bit
# ไม่ต้องใช้สิทธิ์ผู้ดูแลระบบ เรียกจาก install.bat (หรือ: powershell -ExecutionPolicy Bypass -File install.ps1)
#
#   PoodPim\                -> %LOCALAPPDATA%\Programs\PoodPim  (ตัวแอป)
#   engine\                 -> %APPDATA%\poodpim\typhoon-asr\engine  (โมเดลสำหรับ keyword boosting)
#   typhoon-keywords.txt    -> %APPDATA%\poodpim\  (รายการคำ: ใส่ให้เฉพาะเครื่องที่ยังไม่มี ถ้ามีรายการของตัวเองแล้ว
#                              จะไม่แตะ แต่วางของเราไว้เป็น typhoon-keywords.example.txt)
#   personal\*.txt (ถ้ามี)  -> %APPDATA%\poodpim\  (ไฟล์ส่วนตัว เช่น corrections.txt, vocabulary.txt)
# ไฟล์ส่วนตัวเดิมที่ต่างจากของใหม่ถูกเก็บไว้เป็น .bak ตั้งโมเดลเป็น Typhoon สร้างทางลัดใน Start menu
# (PoodPim และ "PoodPim - แก้รายการคำ")
# และรายการใน Settings > Apps (ไว้ถอนการติดตั้ง) แล้วเปิด PoodPim
# ไฟล์นี้ต้องบันทึกเป็น UTF-8 แบบมี BOM (Windows PowerShell 5.1 อ่านภาษาไทยผิดถ้าไม่มี)

$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$App = Join-Path $env:LOCALAPPDATA 'Programs\PoodPim'
$Data = Join-Path $env:APPDATA 'poodpim'
$Exe = Join-Path $App 'PoodPim.exe'

function Fail([string]$m) { Write-Host "ติดตั้งไม่สำเร็จ: $m" -ForegroundColor Red; exit 1 }
function Copy-WithBackup([string]$src, [string]$dst) {
    if ((Test-Path $dst) -and ((Get-FileHash $src).Hash -ne (Get-FileHash $dst).Hash)) {
        Copy-Item $dst "$dst.bak" -Force
        Write-Host "  เก็บไฟล์เดิมไว้ที่ $dst.bak"
    }
    Copy-Item $src $dst -Force
}

if (-not [Environment]::Is64BitOperatingSystem) { Fail 'ต้องใช้ Windows 64-bit' }
if (-not (Test-Path (Join-Path $Here 'PoodPim\PoodPim.exe'))) { Fail 'ไม่เจอ PoodPim\PoodPim.exe: แตกไฟล์ zip ทั้งหมดก่อน แล้วรันจากในโฟลเดอร์ที่แตกออกมา' }

# 1. ปิด PoodPim ที่เปิดอยู่
$running = @(Get-Process PoodPim -ErrorAction SilentlyContinue)
if ($running.Count -gt 0) {
    Write-Host 'ปิด PoodPim ที่เปิดอยู่...'
    foreach ($p in $running) { Stop-Process -Id $p.Id -Force; $p.WaitForExit(5000) | Out-Null }
    Start-Sleep -Milliseconds 500
}

# 2. ตัวแอป
Write-Host "ติดตั้งตัวแอปที่ $App"
New-Item -ItemType Directory -Force -Path $App | Out-Null
if (Test-Path $Exe) { Copy-Item $Exe (Join-Path $App 'PoodPim.exe.bak') -Force }
Copy-Item (Join-Path $Here 'PoodPim\*') $App -Recurse -Force

# 3. ไฟล์ engine สำหรับ keyword boosting
$Engine = Join-Path $Data 'typhoon-asr\engine'
Write-Host "ติดตั้งไฟล์ engine ที่ $Engine"
New-Item -ItemType Directory -Force -Path $Engine | Out-Null
Copy-Item (Join-Path $Here 'engine\*') $Engine -Force

# 4. รายการคำ และไฟล์ส่วนตัว (ถ้ามีโฟลเดอร์ personal)
New-Item -ItemType Directory -Force -Path $Data | Out-Null
$List = Join-Path $Data 'typhoon-keywords.txt'
$OurList = Join-Path $Here 'typhoon-keywords.txt'
if (Test-Path $List) {
    # รายการที่ผู้ใช้ปรับเองแล้ว: ไม่เขียนทับ
    Copy-Item $OurList (Join-Path $Data 'typhoon-keywords.example.txt') -Force
    Write-Host 'เครื่องนี้มีรายการคำของตัวเองอยู่แล้ว: ไม่แตะ'
    Write-Host "  รายการที่มากับชุดนี้อยู่ที่ $Data\typhoon-keywords.example.txt เลือกคำไปใส่เองได้"
}
else {
    Write-Host 'ติดตั้งรายการคำเริ่มต้น typhoon-keywords.txt'
    Copy-Item $OurList $List
}
$Personal = Join-Path $Here 'personal'
if (Test-Path $Personal) {
    foreach ($f in Get-ChildItem $Personal -File -Filter *.txt) {
        Write-Host "ติดตั้งไฟล์ส่วนตัว $($f.Name)"
        Copy-WithBackup $f.FullName (Join-Path $Data $f.Name)
    }
}

# 5. ตั้งโมเดลเป็น Typhoon (ถ้ามี config อยู่แล้ว; เครื่องใหม่ใช้ preset.json ที่มากับแอป)
$Config = Join-Path $Data 'config.json'
if (Test-Path $Config) {
    $text = [IO.File]::ReadAllText($Config)
    if ($text -match '"model"\s*:\s*"[^"]*"') { $text = $text -replace '"model"\s*:\s*"[^"]*"', '"model": "typhoon"' }
    else { $text = $text -replace '\}\s*$', ",`n  `"model`": `"typhoon`"`n}" }
    [IO.File]::WriteAllText($Config, $text)
}

# 6. ทางลัดใน Start menu และรายการใน Settings > Apps
$Lnk = Join-Path ([Environment]::GetFolderPath('Programs')) 'PoodPim.lnk'
$Shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($Lnk)
$Shortcut.TargetPath = $Exe
$Shortcut.WorkingDirectory = $App
$Shortcut.IconLocation = (Join-Path $App 'PoodPim.ico') + ',0'
$Shortcut.Description = 'PoodPim: Thai dictation'
$Shortcut.Save()
# WScript.Shell saves only ASCII file names: save, then rename to the Thai name
$Programs = [Environment]::GetFolderPath('Programs')
$EditLnk = Join-Path $Programs 'PoodPim - แก้รายการคำ.lnk'
$Edit = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $Programs 'PoodPim-keywords.lnk'))
$Edit.TargetPath = Join-Path $env:windir 'notepad.exe'
$Edit.Arguments = "`"$List`""
$Edit.IconLocation = (Join-Path $App 'PoodPim.ico') + ',0'
$Edit.Description = 'แก้รายการคำอังกฤษของ PoodPim (Typhoon keyword boosting)'
$Edit.Save()
Move-Item (Join-Path $Programs 'PoodPim-keywords.lnk') $EditLnk -Force
$Key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\PoodPim'
New-Item -Force -Path $Key | Out-Null
$Values = @{
    DisplayName = 'PoodPim (Typhoon)'; DisplayVersion = (Get-Item $Exe).VersionInfo.ProductVersion; Publisher = 'PoodPim'
    DisplayIcon = (Join-Path $App 'PoodPim.ico'); InstallLocation = $App
    URLInfoAbout = 'https://github.com/doyze/PoodPim'; UninstallString = "`"$Exe`" --uninstall"
}
foreach ($k in $Values.Keys) { if ($Values[$k]) { Set-ItemProperty -Path $Key -Name $k -Value $Values[$k] } }
foreach ($k in 'NoModify', 'NoRepair') { Set-ItemProperty -Path $Key -Name $k -Value 1 -Type DWord }

# 7. Visual C++ Runtime (PoodPim.exe ต้องใช้ msvcp140.dll ซึ่งเครื่องส่วนใหญ่มีอยู่แล้ว)
$Sys = if ([Environment]::Is64BitProcess) { 'System32' } else { 'Sysnative' }
$missing = 'msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll' | Where-Object { -not (Test-Path (Join-Path $env:windir "$Sys\$_")) }
if ($missing) {
    Write-Host 'เครื่องนี้ยังไม่มี Microsoft Visual C++ Runtime ซึ่ง PoodPim ต้องใช้' -ForegroundColor Yellow
    Write-Host 'ดาวน์โหลดและติดตั้งจาก https://aka.ms/vs/17/release/vc_redist.x64.exe แล้วเปิด PoodPim จาก Start menu' -ForegroundColor Yellow
}
else { Start-Process -FilePath $Exe -WorkingDirectory $App }

Write-Host ''
Write-Host 'ติดตั้งเสร็จแล้ว' -ForegroundColor Green
Write-Host '- ไอคอนไมโครโฟนอยู่ข้างนาฬิกา กด Alt ขวาค้างไว้แล้วพูด'
Write-Host '- ครั้งแรกแอปจะดาวน์โหลดโมเดล Typhoon (~140 MB) ถ้าถาม ให้กดดาวน์โหลด'
Write-Host '- แก้รายการคำ: Start menu › "PoodPim - แก้รายการคำ" บันทึกแล้วปิดเปิด PoodPim ใหม่'
