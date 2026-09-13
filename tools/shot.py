"""启动修改器并截图窗口，便于逐轮核对美化效果。

PowerShell 用 -EncodedCommand（UTF-16LE + Base64）传入，彻底绕开
中文路径/脚本编码的坑（见本机 .ps1 必须带 BOM 的教训）。
"""
import base64, subprocess, sys, os, time

PS = r'''
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  public struct RECT { public int L; public int T; public int R; public int B; }
}
"@
$p = Get-Process java,javaw -ErrorAction SilentlyContinue |
     Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { Write-Output "NOWINDOW"; exit 1 }
$h = $p.MainWindowHandle
[W]::ShowWindow($h, 9) | Out-Null
[W]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 900
$r = New-Object W+RECT
[W]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.R - $r.L
$ht = $r.B - $r.T
if ($w -le 0 -or $ht -le 0) { Write-Output "BADRECT"; exit 1 }
$bmp = New-Object System.Drawing.Bitmap $w, $ht
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[W]::PrintWindow($h, $hdc, 2) | Out-Null
$g.ReleaseHdc($hdc)
$g.Dispose()
$bmp.Save($env:SHOT_OUT, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output ("OK " + $w + "x" + $ht)
'''


def run_ps(script, env=None):
    cmd = base64.b64encode(script.encode('utf-16-le')).decode()
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run(['powershell', '-NoProfile', '-EncodedCommand', cmd],
                          capture_output=True, text=True, encoding='utf-8',
                          errors='replace', env=e).stdout


def capture(out_png, wait=14):
    return run_ps(PS, {'SHOT_OUT': out_png}).strip()


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else r'E:\a修改器\_work\shot.png'
    print('窗口截图:', capture(out))
    print('文件:', out, os.path.getsize(out) if os.path.exists(out) else '不存在')
