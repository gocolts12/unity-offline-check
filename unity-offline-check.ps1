#Requires -Version 5.1
<#
Native PowerShell entrypoint for unity-offline-check.
Mirrors the bash `unity-offline-check` script: all | csharp | shaders | meta | help
#>

$Root = $PSScriptRoot
$script:code = 0

function Show-Usage {
@'
Usage: unity-offline-check.ps1 <command> [options]

Commands:
  all       Run meta, shaders, and csharp checks (default)
  csharp    Compile-check Editor + Player C# assemblies via GameCI + .NET 8
  shaders   Compile-check .shader and .hlsl files via dxc/fxc + shader stubs
  meta      Check (or --fix) Unity .meta files with deterministic GUIDs
  version   Show the installed version
  help      Show this help message

Common options:
  --project DIR   Unity project root holding Assets/ (default: . or ./unity)
  -q, --quiet     Print only errors and each check's final PASS/FAIL line
  --version       Show the installed version

Examples:
  .\unity-offline-check.ps1 meta --project .\unity
  .\unity-offline-check.ps1 meta --project .\unity --fix
  .\unity-offline-check.ps1 shaders --project .\unity
  .\unity-offline-check.ps1 csharp --project .\unity
  .\unity-offline-check.ps1 all --project .\unity
  .\unity-offline-check.ps1 all --project .\unity --quiet
'@ | Write-Host
}

function Fail([string]$msg) {
    [Console]::Error.WriteLine("unity-offline-check: $msg")
    exit 2
}

function Get-OptValue([string[]]$items, [int]$index) {
    if ($index + 1 -ge $items.Count) { Fail "$($items[$index]) requires a value" }
    return $items[$index + 1]
}

# ---- Python (for the meta and shaders checks) ----
function Find-Python {
    foreach ($c in @(@('python3'), @('python'), @('py', '-3'))) {
        $cmd = Get-Command $c[0] -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $cmd) { continue }
        $pre = @($c | Select-Object -Skip 1)
        try {
            # Skips the Microsoft Store "python" stub, which fails when run.
            & $cmd.Source @pre --version *> $null
            if ($LASTEXITCODE -eq 0) { return ,(@($cmd.Source) + $pre) }
        } catch { }
    }
    return $null
}

function Invoke-PyScript([string]$name, [string[]]$scriptArgs) {
    $py = Find-Python
    if (-not $py) { Fail 'Python 3.10+ was not found on PATH (tried python3, python, py -3).' }
    $exe = $py[0]
    $pre = @($py | Select-Object -Skip 1)
    & $exe @pre (Join-Path $Root "scripts/$name") @scriptArgs
    $script:code = $LASTEXITCODE
}

# ---- bash (for the csharp check, which is a bash script) ----
function Find-GitBash {
    $candidates = @()
    $git = Get-Command git.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($git) {
        $gitRoot = Split-Path (Split-Path $git.Source -Parent) -Parent
        $candidates += (Join-Path $gitRoot 'bin\bash.exe')
    }
    $candidates += (Join-Path $env:ProgramFiles 'Git\bin\bash.exe')
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return $null
}

function ConvertTo-UnixStylePath([string]$p) {
    $full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($p)
    return $full.Replace('\', '/')
}

function ConvertTo-WslPath([string]$p) {
    if ($p -match '^([A-Za-z]):/(.*)$') {
        return "/mnt/$($Matches[1].ToLower())/$($Matches[2])"
    }
    return $p
}

# Rewrites the values of --project and --cache so bash can understand them.
function Convert-PathOptions([string[]]$items, [bool]$forWsl) {
    $out = New-Object System.Collections.Generic.List[string]
    $i = 0
    while ($i -lt $items.Count) {
        $item = $items[$i]
        if (($item -eq '--project' -or $item -eq '--cache') -and ($i + 1 -lt $items.Count)) {
            $value = ConvertTo-UnixStylePath $items[$i + 1]
            if ($forWsl) { $value = ConvertTo-WslPath $value }
            $out.Add($item)
            $out.Add($value)
            $i += 2
        } else {
            $out.Add($item)
            $i += 1
        }
    }
    return ,$out.ToArray()
}

function Invoke-CSharp([string[]]$csArgs) {
    $scriptPath = (Join-Path $Root 'scripts/offline_unity_compile.sh').Replace('\', '/')

    $gitBash = Find-GitBash
    if ($gitBash) {
        $conv = Convert-PathOptions $csArgs $false
        & $gitBash $scriptPath @conv
        $script:code = $LASTEXITCODE
        return
    }

    $wsl = Get-Command wsl.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($wsl) {
        $conv = Convert-PathOptions $csArgs $true
        & $wsl.Source bash (ConvertTo-WslPath $scriptPath) @conv
        $script:code = $LASTEXITCODE
        return
    }

    Fail 'The csharp check needs bash. Install Git for Windows (Git Bash) or WSL.'
}

# ---- Parse the command (same rules as the bash script) ----
$rest = @($args)
$cmd = 'all'
if ($rest.Count -gt 0 -and $rest[0] -in @('all', 'csharp', 'shaders', 'meta', 'version', '--version', 'help', '-h', '--help')) {
    $cmd = $rest[0]
    $rest = @($rest | Select-Object -Skip 1)
}

switch ($cmd) {
    { $_ -in @('help', '-h', '--help') } {
        Show-Usage
        exit 0
    }

    { $_ -in @('version', '--version') } {
        $version = (Get-Content -LiteralPath (Join-Path $Root 'VERSION') -Raw).Trim()
        Write-Output $version
        exit 0
    }

    'csharp' {
        Invoke-CSharp $rest
        exit $script:code
    }

    'shaders' {
        Invoke-PyScript 'offline_shader_compile.py' $rest
        exit $script:code
    }

    'meta' {
        $metaArgs = New-Object System.Collections.Generic.List[string]
        $i = 0
        while ($i -lt $rest.Count) {
            if ($rest[$i] -eq '--project') {
                $v = Get-OptValue $rest $i
                $metaArgs.Add('--assets')
                $metaArgs.Add("$v/Assets")
                $i += 2
            } else {
                $metaArgs.Add($rest[$i])
                $i += 1
            }
        }
        Invoke-PyScript 'unity_meta.py' $metaArgs.ToArray()
        exit $script:code
    }

    'all' {
        # Each check rejects options it does not know, so send each option only where it belongs.
        $project = ''
        $quiet = $false
        $verbose = $false
        $shaderArgs = New-Object System.Collections.Generic.List[string]
        $csharpArgs = New-Object System.Collections.Generic.List[string]

        $i = 0
        while ($i -lt $rest.Count) {
            $a = $rest[$i]
            if ($a -eq '--project') {
                $v = Get-OptValue $rest $i
                $project = $v
                $shaderArgs.Add($a); $shaderArgs.Add($v)
                $csharpArgs.Add($a); $csharpArgs.Add($v)
                $i += 2
            } elseif ($a -eq '--image-tag' -or $a -eq '--cache') {
                $v = Get-OptValue $rest $i
                $csharpArgs.Add($a); $csharpArgs.Add($v)
                $i += 2
            } elseif ($a -eq '--keep') {
                $csharpArgs.Add($a)
                $i += 1
            } elseif ($a -eq '--compiler' -or $a -eq '--assets-subdir' -or $a -eq '--jobs') {
                $v = Get-OptValue $rest $i
                $shaderArgs.Add($a); $shaderArgs.Add($v)
                $i += 2
            } elseif ($a -eq '-v' -or $a -eq '--verbose') {
                $verbose = $true
                $shaderArgs.Add('--verbose')
                $csharpArgs.Add('--verbose')
                $i += 1
            } elseif ($a -eq '-q' -or $a -eq '--quiet') {
                $quiet = $true
                $shaderArgs.Add('--quiet')
                $csharpArgs.Add('--quiet')
                $i += 1
            } else {
                $shaderArgs.Add($a)
                $i += 1
            }
        }

        # Reject this before running anything, rather than letting two of the three checks fail on it.
        if ($quiet -and $verbose) { Fail '--quiet and --verbose cannot be used together' }

        $metaArgs = New-Object System.Collections.Generic.List[string]
        if ($project -ne '') {
            $metaArgs.Add('--assets')
            $metaArgs.Add("$project/Assets")
        }
        if ($quiet) { $metaArgs.Add('--quiet') }

        $status = 0

        if (-not $quiet) { Write-Host '== [1/3] Checking Unity .meta files ==' }
        Invoke-PyScript 'unity_meta.py' $metaArgs.ToArray()
        if ($script:code -ne 0) { $status = $script:code }

        if (-not $quiet) { Write-Host ''; Write-Host '== [2/3] Checking Unity shaders ==' }
        Invoke-PyScript 'offline_shader_compile.py' $shaderArgs.ToArray()
        if ($script:code -ne 0) { $status = $script:code }

        if (-not $quiet) { Write-Host ''; Write-Host '== [3/3] Compile-checking Unity C# (Editor + Player) ==' }
        Invoke-CSharp $csharpArgs.ToArray()
        if ($script:code -ne 0) { $status = $script:code }

        exit $status
    }
}