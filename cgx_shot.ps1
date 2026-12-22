# cgx_shot.ps1 — 无交互批量出图：cgx -b 命令文件 → Win32 PrintWindow 抓窗口 → PNG
#
# 用法:
#   pwsh tools\cgx_shot.ps1 -Frd "…\run_snecer\SNEAC.frd" -Commands "ds 3 e 4`nview elem on" -Out "…\cpress.png"
#   pwsh tools\cgx_shot.ps1 -Frd "…\AXNC_mp.frd" -Commands "ds 4 e 1`nview elem on" -Out "…\mpri.png"
#
# 说明:
#   - cgx 的 hcpy(tga/png) 在本机抓不到 3D 模型（只有图例），所以改成抓窗口（PrintWindow, PW_RENDERFULLCONTENT）。
#   - 命令里的 dataset/entity 编号要先知道: DISP=1,STRESS=2,CONTACT=3…（按 frd 里 -4 块顺序）；
#     可用 ds 命令试，或看 frd 的 " -4 " 行。
param(
  [Parameter(Mandatory=$true)][string]$Frd,
  [Parameter(Mandatory=$true)][string]$Out,
  [string]$Commands = "",
  [int]$WaitSec = 8,
  [switch]$KeepOpen,
  [string]$CgxExe = ""
)

if (-not $CgxExe) { $CgxExe = $env:CGX_EXE }
if (-not $CgxExe) {
  $cand = Join-Path $PSScriptRoot 'ccx\calculix_2.24_4win\cgx_STATIC.exe'
  if (Test-Path $cand) { $CgxExe = $cand } else { $CgxExe = Join-Path $PSScriptRoot 'cgx_STATIC.exe' }
}

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class CgxWinCap {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
}
"@

$frdPath = (Resolve-Path $Frd).Path
$work = Split-Path $frdPath -Parent
$frdName = Split-Path $frdPath -Leaf
$cmdFile = Join-Path $work '__cgx_shot.fbd'

$lines = @("read $frdName")
if ($Commands) { $lines += ($Commands -split "`r?`n" | Where-Object { $_.Trim() }) }
Set-Content -Path $cmdFile -Value $lines -Encoding ASCII

# 先清掉已存在的 cgx
Get-Process cgx_STATIC -ErrorAction SilentlyContinue | ForEach-Object { try { $_.Kill() } catch {} }
Start-Sleep -Milliseconds 800

cmd /c "cd /d `"$work`" && start `"`" `"$CgxExe`" -b __cgx_shot.fbd"
$deadline = (Get-Date).AddSeconds(25)
$p = $null
while ((Get-Date) -lt $deadline) {
  $p = Get-Process cgx_STATIC -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($p -and $p.MainWindowHandle -ne 0) { break }
  Start-Sleep -Milliseconds 500
}
if (-not $p) { throw "cgx_STATIC 没有启动" }
Start-Sleep -Seconds $WaitSec

$p.Refresh()
$h = $p.MainWindowHandle
$r = New-Object CgxWinCap+RECT
[CgxWinCap]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.R - $r.L; $hh = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
$ok = [CgxWinCap]::PrintWindow($h, $hdc, 2)
$g.ReleaseHdc($hdc); $g.Dispose()

$outPath = [System.IO.Path]::GetFullPath($Out)
$bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
if (-not $KeepOpen) { try { $p.Kill() } catch {} }
Write-Output ("saved $outPath ({0}x{1}, PrintWindow={2})" -f $w, $hh, $ok)
