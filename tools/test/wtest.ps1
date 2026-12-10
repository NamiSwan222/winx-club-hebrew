<#
In-game test of the Winx Club Hebrew pack, direct route (hand-placed files, as GAMES.md "Testing" says).

  wtest.ps1 backup    back up the save folder, the settings in the registry and the game files' hashes
  wtest.ps1 install   place the pack's files by hand (only those the launcher would place, checked against the zip)
  wtest.ps1 run       start WCMQ.exe -tirgumim_he (proxy debug log on); -ViaSteam: steam -applaunch 5189950 -tirgumim_he
  wtest.ps1 steam     start the game from Steam without the argument (must be the original English game)
  wtest.ps1 status    is the game running, what the proxy log says, how many English texts the text log caught
  wtest.ps1 restore   remove the pack, keep the text log in work\test, put the save folder and settings back,
                      check the game files are unchanged

Steam Cloud for the game must be off before "run" (Steam > Winx Club > Properties > General). This script does
not change Steam settings. It never deletes a save: files the test creates in the save folder are moved into the
backup folder ("test-created").
#>
param(
    [Parameter(Mandatory)][ValidateSet('backup', 'install', 'run', 'steam', 'status', 'restore')][string]$Step,
    [switch]$ViaSteam,
    [string]$Game = 'D:\SteamLibrary\steamapps\common\Winx Club - Moonlight Quest',
    # for a dry run of the script itself on a scratch copy
    [string]$Saves = (Join-Path $env:USERPROFILE 'AppData\LocalLow\Balio Studio SRL\Winx Club - Moonlight Quest'),
    [string]$RegKey = 'HKCU\Software\Balio Studio SRL\Winx Club - Moonlight Quest',
    [string]$Backups = 'D:\AIStuff\Tirgumim\save-backups'
)
$ErrorActionPreference = 'Stop'
$root = Resolve-Path "$PSScriptRoot\..\.."
$zip = Join-Path $root 'work\out\winx-club-he-1.0.0.zip'
$build = Join-Path $root 'work\build'
$saves = $Saves
$regKey = $RegKey
$backups = $Backups
$latest = Join-Path $backups 'WINX-latest.txt'
$steamExe = Join-Path (Get-ItemProperty 'HKCU:\Software\Valve\Steam').SteamPath 'steam.exe'
$proxyLog = Join-Path $env:TEMP 'tirgumim_proxy.log'
$he = Join-Path $Game 'tirgumim\he'

function Hash($p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() }
function Assert-NotRunning { if (Get-Process WCMQ -ErrorAction SilentlyContinue) { throw 'WCMQ.exe is running: close the game first (Escape and the menu, never Enter).' } }
function Backup-Dir { if (-not (Test-Path $latest)) { throw 'No backup: run "wtest.ps1 backup" first.' }; (Get-Content $latest -Raw).Trim() }
function Manifest {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try { $r = New-Object IO.StreamReader($z.GetEntry('tirgumim-pack.json').Open()); $r.ReadToEnd() | ConvertFrom-Json } finally { $z.Dispose() }
}
# the game's own files the pack reads (never written by the pack) plus the exe and the DLLs next to it
function Game-Files { @(Get-ChildItem -LiteralPath $Game -File | Where-Object Name -ne 'version.dll') + @((Manifest).patches | ForEach-Object { Get-Item -LiteralPath (Join-Path $Game $_.path) }) }

switch ($Step) {
    'backup' {
        Assert-NotRunning
        $dst = Join-Path $backups ('WINX-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        New-Item -ItemType Directory -Path $dst | Out-Null
        if (Test-Path $saves) { Copy-Item -LiteralPath $saves -Destination (Join-Path $dst 'LocalLow') -Recurse }
        $null = cmd /c "reg.exe export `"$regKey`" `"$(Join-Path $dst 'prefs.reg')`" /y 2>&1"
        $h = [ordered]@{}; foreach ($f in Game-Files) { $h[$f.FullName.Substring($Game.Length + 1)] = Hash $f.FullName }
        $h | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $dst 'game-hashes.json')
        [pscustomobject]@{ versionDll = (Test-Path "$Game\version.dll"); tirgumim = (Test-Path "$Game\tirgumim") } | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $dst 'before.json')
        Set-Content -Encoding utf8 $latest $dst
        "Backup: $dst"
        "  save folder: " + $(if (Test-Path $saves) { (Get-ChildItem -LiteralPath $saves -Recurse -File | ForEach-Object Name) -join ', ' } else { '(none)' })
        "  game files hashed: $($h.Count)"
    }
    'install' {
        Assert-NotRunning
        $b = Backup-Dir
        $m = Manifest
        foreach ($p in $m.patches) {
            $src = Join-Path $Game $p.path
            if ((Hash $src) -ne $p.fromSha256) { throw "$($p.path): the installed game is not the version the pack was made for." }
            $out = Join-Path $build (Split-Path $p.output -Leaf)
            if ((Hash $out) -ne $p.toSha256) { throw "${out} is not the file the zip's patch makes: rebuild (build.py, make-pack)." }
        }
        if ((Test-Path "$Game\version.dll") -and (Hash "$Game\version.dll") -ne ($m.files | Where-Object path -eq 'version.dll').sha256) {
            throw "$Game\version.dll exists and is not ours: stopping."
        }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $z = [IO.Compression.ZipFile]::OpenRead($zip)
        try {
            foreach ($f in $m.files) {
                $t = Join-Path $Game $f.path; New-Item -ItemType Directory -Force -Path (Split-Path $t) | Out-Null
                [IO.Compression.ZipFileExtensions]::ExtractToFile($z.GetEntry('files/' + $f.path), $t, $true)
                if ((Hash $t) -ne $f.sha256) { throw "${t}: hash differs from the manifest." }
            }
        } finally { $z.Dispose() }
        foreach ($p in $m.patches) { Copy-Item -LiteralPath (Join-Path $build (Split-Path $p.output -Leaf)) -Destination (Join-Path $Game $p.output) -Force }
        New-Item -ItemType File -Force -Path (Join-Path $he 'textlog.on') | Out-Null
        "Installed $($m.files.Count) files and $($m.patches.Count) patched files into $Game (text log on). Backup: $b"
    }
    'run' {
        Assert-NotRunning
        if (-not (Test-Path (Join-Path $he 'redirect.cfg'))) { throw 'Pack not installed: run "wtest.ps1 install".' }
        Remove-Item -LiteralPath $proxyLog -ErrorAction SilentlyContinue
        $env:TIRGUMIM_DEBUG = '1'
        if ($ViaSteam) { Start-Process $steamExe -ArgumentList '-applaunch', '5189950', '-tirgumim_he' }
        else { Start-Process (Join-Path $Game 'WCMQ.exe') -ArgumentList '-tirgumim_he' -WorkingDirectory $Game }
        'Started. In ~20 s run "wtest.ps1 status": the proxy log must show "activate: Hebrew session".'
        '(The log is only written for a direct start; for -ViaSteam judge by the screen.)'
    }
    'steam' {
        Assert-NotRunning
        Start-Process $steamExe -ArgumentList '-applaunch', '5189950'
        'Started from Steam without the argument: the menus must be English.'
    }
    'status' {
        $p = Get-Process WCMQ -ErrorAction SilentlyContinue
        'WCMQ.exe: ' + $(if ($p) { "running, pid $($p.Id), args: " + (Get-CimInstance Win32_Process -Filter "ProcessId=$($p.Id)").CommandLine } else { 'not running' })
        if (Test-Path $proxyLog) { 'Proxy log:'; Get-Content $proxyLog -Tail 25 | ForEach-Object { "  $_" } } else { 'Proxy log: none' }
        $tl = Join-Path $he 'textlog.txt'
        if (Test-Path $tl) { "Text log: $((Get-Content $tl).Count) English texts shown untranslated (kept in work\test at restore)" }
    }
    'restore' {
        Assert-NotRunning
        $b = Backup-Dir
        $keep = Join-Path $root 'work\test'; New-Item -ItemType Directory -Force -Path $keep | Out-Null
        if (Test-Path "$he\textlog.txt") { Copy-Item "$he\textlog.txt" (Join-Path $keep ('textlog-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.txt')) }
        $m = Manifest
        if (Test-Path "$Game\version.dll") {
            if ((Hash "$Game\version.dll") -eq ($m.files | Where-Object path -eq 'version.dll').sha256) { Remove-Item -LiteralPath "$Game\version.dll" }
            else { Write-Warning "$Game\version.dll is not ours: left in place." }
        }
        if (Test-Path "$Game\tirgumim") { Remove-Item -LiteralPath "$Game\tirgumim" -Recurse -Force }
        # save folder: files the test created go to the backup folder; the user's files come back from the backup
        $bs = Join-Path $b 'LocalLow'
        if (Test-Path $saves) {
            foreach ($f in Get-ChildItem -LiteralPath $saves -Recurse -File) {
                $rel = $f.FullName.Substring($saves.Length + 1)
                if (-not (Test-Path (Join-Path $bs $rel))) {
                    $t = Join-Path $b "test-created\$rel"; New-Item -ItemType Directory -Force -Path (Split-Path $t) | Out-Null
                    Move-Item -LiteralPath $f.FullName -Destination $t
                    "  moved test file $rel to $t"
                }
            }
        }
        if (Test-Path $bs) { Copy-Item -Path "$bs\*" -Destination $saves -Recurse -Force }
        if (Test-Path (Join-Path $b 'prefs.reg')) {
            $null = cmd /c "reg.exe delete `"$regKey`" /f 2>&1"
            $null = cmd /c "reg.exe import `"$(Join-Path $b 'prefs.reg')`" 2>&1"
        }
        $before = Get-Content (Join-Path $b 'game-hashes.json') -Raw | ConvertFrom-Json
        $bad = @($before.PSObject.Properties | Where-Object { -not (Test-Path (Join-Path $Game $_.Name)) -or (Hash (Join-Path $Game $_.Name)) -ne $_.Value } | ForEach-Object Name)
        'Restored from ' + $b
        'Game files: ' + $(if ($bad) { 'CHANGED: ' + ($bad -join ', ') } else { "all $(@($before.PSObject.Properties).Count) unchanged" })
        'version.dll: ' + $(if (Test-Path "$Game\version.dll") { 'present' } else { 'gone' }) + '; tirgumim folder: ' + $(if (Test-Path "$Game\tirgumim") { 'present' } else { 'gone' })
    }
}
