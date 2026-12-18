[CmdletBinding()]
param([string]$Root, [string]$Python, [switch]$NoStartup, [switch]$NoDesktop)
$ErrorActionPreference='Stop'
$base = Join-Path $env:LOCALAPPDATA 'ChatBridge'
$marker=Join-Path $base 'location.txt'
if (!$Python) { $Python=(Get-Command python.exe -ErrorAction Stop).Source }
$Python=(Resolve-Path -LiteralPath $Python).Path
$pythonw=Join-Path (Split-Path -Parent $Python) 'pythonw.exe'
if (!(Test-Path -LiteralPath $pythonw -PathType Leaf)) {throw 'Need pythonw.exe'}
& $Python -B -c 'import sys,sqlite3,ctypes,tkinter; assert sys.version_info >= (3,10)'
if ($LASTEXITCODE) {throw 'Python 3.10+ and tkinter required'}
if (!$Root) {
 if (Test-Path -LiteralPath $marker) {$Root=(Get-Content -LiteralPath $marker -Encoding UTF8 -Raw).Trim()}
 else {$Root=$base}
}
$Root=[IO.Path]::GetFullPath($Root).TrimEnd('\')
if ($Root -match '^[A-Za-z]:$') {throw 'Use a dedicated local folder'}
if ($Root.StartsWith('\\') -or $Root -eq [IO.Path]::GetPathRoot($Root)) {throw 'Use a dedicated local folder'}
if ((Test-Path -LiteralPath $marker) -and (Get-Content -LiteralPath $marker -Raw -Encoding UTF8).Trim() -ne $Root) {throw 'Different archive already configured. Preserve it first.'}
$priv=Join-Path $Root 'private'
foreach ($dir in @($base,$Root,$priv)) {
 if (Test-Path -LiteralPath $dir) {
  if ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected reparse point'}
  if ($dir -eq $priv -and !(Test-Path -LiteralPath (Join-Path $priv 'ready')) -and (Get-ChildItem -LiteralPath $priv -Force)) {throw 'Unrelated folder exists'}
 } else { New-Item -ItemType Directory -Path $dir | Out-Null }
}
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
& icacls.exe $priv /inheritance:r /grant:r "*$($sid):(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
if ($LASTEXITCODE) {throw 'Cannot secure archive'}
$utf8=[Text.UTF8Encoding]::new($false)
foreach ($d in @('queue',([string][char]0x5bfc+[char]0x5165))) {
 $dir=Join-Path $priv $d
 if (!(Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
 if ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected subfolder'}
}
[IO.File]::WriteAllText((Join-Path $priv 'ready'),'ChatBridge/1',$utf8)
[IO.File]::WriteAllText($marker,$Root,$utf8)
$program=Join-Path $PSScriptRoot 'bridge.py'
[IO.File]::WriteAllText((Join-Path $base 'runtime.json'),(@{python=$Python;program=$program;root=$Root}|ConvertTo-Json -Compress),$utf8)
$env:CHAT_BRIDGE_HOME=$Root
& $Python -B -X utf8 $program scan
if ($LASTEXITCODE) {throw 'Scan failed'}
$shell=New-Object -ComObject WScript.Shell
function New-ChatBridgeLink([string]$Folder,[string]$Name,[string]$Mode) {
 $file=Join-Path $Folder ($Name+'.lnk')
 $link=$shell.CreateShortcut($file)
 if ((Test-Path -LiteralPath $file) -and $link.Arguments -notlike '*bridge.py*') {throw 'Unrelated shortcut exists'}
 $link.TargetPath=$pythonw
 $link.Arguments='-B -X utf8 "'+$program+'" '+$Mode+' --root "'+$Root+'"'
 $link.WorkingDirectory=$PSScriptRoot
 $link.Description='Chat Bridge'
 $link.IconLocation=Join-Path $env:SystemRoot 'System32\imageres.dll,102'
 $link.Save()
}
$title=-join ([char[]](0x8de8,0x8d26,0x53f7,0x7eed,0x804a))
New-ChatBridgeLink $Root $title 'gui'
if (!$NoDesktop) {New-ChatBridgeLink ([Environment]::GetFolderPath('DesktopDirectory')) $title 'gui'}
if (!$NoStartup) {
 New-ChatBridgeLink ([Environment]::GetFolderPath('Startup')) 'ChatBridge' 'watch'
 [IO.File]::WriteAllText((Join-Path $priv 'watch.enabled'),'ChatBridge/1',$utf8)
 if (!(Test-Path (Join-Path $priv 'pause'))) {
  Start-Process -FilePath $pythonw -WindowStyle Hidden -ArgumentList ('-B -X utf8 "'+$program+'" watch --root "'+$Root+'"') -WorkingDirectory $PSScriptRoot
 }
}
& $Python -B -X utf8 $program status
