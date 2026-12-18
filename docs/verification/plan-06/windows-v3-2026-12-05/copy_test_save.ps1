# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
param([Parameter(Mandatory=$true)][string]$SourceSlot,[Parameter(Mandatory=$true)][string]$Destination,[Parameter(Mandatory=$true)][string[]]$Names,[Parameter(Mandatory=$true)][string[]]$ProtectedRoots)
$ErrorActionPreference='Stop'
function Assert-NoReparse([string]$p) {
    $cursor=[System.IO.Path]::GetFullPath($p)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item=Get-Item -LiteralPath $cursor -Force
            if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { throw "Reparse point rejected: $cursor" }
        }
        $parent=[System.IO.Path]::GetDirectoryName($cursor)
        if ($parent -eq $cursor) { break }; $cursor=$parent
    }
}
$src=[System.IO.Path]::GetFullPath($SourceSlot).TrimEnd('\')
$dst=[System.IO.Path]::GetFullPath($Destination).TrimEnd('\')
if ($dst.Equals($src,[StringComparison]::OrdinalIgnoreCase) -or $dst.StartsWith($src+'\',[StringComparison]::OrdinalIgnoreCase) -or $src.StartsWith($dst+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Overlapping paths rejected' }
if ($ProtectedRoots.Count -eq 0) { throw 'Explicit game/mod/Workshop/Save protected roots required' }
foreach ($protected in $ProtectedRoots) {
    $guard=[System.IO.Path]::GetFullPath($protected).TrimEnd('\'); Assert-NoReparse $guard
    if ($dst.Equals($guard,[StringComparison]::OrdinalIgnoreCase) -or $dst.StartsWith($guard+'\',[StringComparison]::OrdinalIgnoreCase) -or $guard.StartsWith($dst+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Destination overlaps a protected root' }
}
if (Test-Path -LiteralPath $dst) { throw 'Destination must be new; overwrite rejected' }
if ($Names.Count -eq 0 -or ($Names | Select-Object -Unique).Count -ne $Names.Count) { throw 'Empty or duplicate selection rejected' }
Assert-NoReparse $src; Assert-NoReparse ([System.IO.Path]::GetDirectoryName($dst))
$before=@()
foreach ($name in $Names) {
    if ($name -ne [System.IO.Path]::GetFileName($name) -or $name -match '[:/\\]' -or $name -in '.', '..') { throw 'Only explicit leaf filenames allowed' }
    $file=Join-Path $src $name; Assert-NoReparse $file
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing selected file: $name" }
    $item=Get-Item -LiteralPath $file
    $before+= [pscustomobject]@{name=$name;bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash}
}
New-Item -ItemType Directory -Path $dst | Out-Null
$report=@()
foreach ($row in $before) {
    $file=Join-Path $src $row.name; $copy=Join-Path $dst $row.name
    Assert-NoReparse $file
    Copy-Item -LiteralPath $file -Destination $copy -ErrorAction Stop
    $after=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
    $copied=(Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash
    $same=$row.sha256 -eq $after -and $row.sha256 -eq $copied -and (Get-Item -LiteralPath $copy).Length -eq $row.bytes
    $report+=[pscustomobject]@{name=$row.name;bytes=$row.bytes;original_before=$row.sha256;original_after=$after;copy_sha256=$copied;match=$same}
    if (-not $same) { $report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $dst 'copy-manifest-failed.json') -Encoding utf8; throw 'Fingerprint mismatch; stop analysis and retain original' }
}
$report | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $dst 'copy-manifest.json') -Encoding utf8
Write-Output 'Copy prepared; analysis still requires explicit user approval. No active Save was modified.'
