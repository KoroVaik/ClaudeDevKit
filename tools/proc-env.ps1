# Prints the environment variables of the PC Service session process (the `claude --print --sdk-url` child of the
# `claude remote-control --name "PC Service"` server) whose names match -Name, as NAME=value. Read-only: it reads the
# process's environment block (PEB). Use: powershell -ExecutionPolicy Bypass -File tools/proc-env.ps1 [-Name <regex>]
param([string]$Name = 'CLAUDE_CODE_AUTO_COMPACT_WINDOW', [int]$ProcId = 0)
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class PEnv {
  [DllImport("ntdll.dll")] static extern int NtQueryInformationProcess(IntPtr h, int c, byte[] b, int l, out int r);
  [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(int a, bool i, int p);
  [DllImport("kernel32.dll")] static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, IntPtr s, out IntPtr r);
  static IntPtr RP(IntPtr h, long a){ var b=new byte[8]; IntPtr r; ReadProcessMemory(h,(IntPtr)a,b,(IntPtr)8,out r); return (IntPtr)BitConverter.ToInt64(b,0); }
  public static string Get(int pid){
    IntPtr h=OpenProcess(0x0410,false,pid); var pbi=new byte[48]; int rl;
    NtQueryInformationProcess(h,0,pbi,48,out rl);
    long peb=BitConverter.ToInt64(pbi,8);
    IntPtr pp=RP(h,peb+0x20);
    IntPtr env=RP(h,(long)pp+0x80);
    var sz=new byte[8]; IntPtr r; ReadProcessMemory(h,(IntPtr)((long)pp+0x3F0),sz,(IntPtr)8,out r);
    long n=BitConverter.ToInt64(sz,0); if(n<=0||n>1000000) n=65536;
    var buf=new byte[n]; ReadProcessMemory(h,env,buf,(IntPtr)n,out r);
    return Encoding.Unicode.GetString(buf);
  }
}
"@
if (-not $ProcId) {
    $all = @(Get-CimInstance Win32_Process -Filter "Name='claude.exe'")
    $server = $all | Where-Object { $_.CommandLine -match '\sremote-control\s' -and $_.CommandLine -match '--name "?PC Service' } | Select-Object -First 1
    if (-not $server) { Write-Output 'PC Service server not running'; exit 1 }
    $child = $all | Where-Object { $_.ParentProcessId -eq $server.ProcessId -and $_.CommandLine -match '--sdk-url' } | Sort-Object CreationDate | Select-Object -First 1
    if (-not $child) { Write-Output "no session process under server $($server.ProcessId)"; exit 1 }
    $ProcId = $child.ProcessId
}
Write-Output "pid $ProcId"
([PEnv]::Get($ProcId)) -split "`0" | Where-Object { $_ -ne '' -and ($_ -split '=', 2)[0] -match $Name } | Sort-Object
