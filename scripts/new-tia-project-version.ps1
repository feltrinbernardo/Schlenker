[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter()]
    [string]$ProjectRoot = 'C:\Tia Projects\Development\Schlenker_v0013\Schlenker_v0013',

    [Parameter()]
    [string]$VaultRoot = 'C:\Tia Projects\VersionControl\Schlenker',

    [Parameter(Mandatory)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]+$')]
    [string]$VersionId,

    [Parameter()]
    [ValidateSet('candidate', 'approved', 'superseded')]
    [string]$LifecycleStatus = 'candidate',

    [Parameter()]
    [string]$ParentVersionId,

    [Parameter()]
    [switch]$SetCurrent,

    [Parameter()]
    [string]$PlcSourceRoot,

    [Parameter()]
    [string]$OfficialArchive
)

$ErrorActionPreference = 'Stop'

function Get-Sha256Text {
    param([Parameter(Mandatory)][string]$Text)

    $algorithm = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($Text)
        $hash = $algorithm.ComputeHash($bytes)
        return ([System.BitConverter]::ToString($hash) -replace '-', '')
    }
    finally {
        $algorithm.Dispose()
    }
}

function Get-SourceInventory {
    param(
        [Parameter(Mandatory)][string]$Root,
        [Parameter(Mandatory)][string[]]$TopLevelPaths
    )

    $files = foreach ($topLevelPath in $TopLevelPaths) {
        if (Test-Path -LiteralPath $topLevelPath -PathType Container) {
            Get-ChildItem -LiteralPath $topLevelPath -Recurse -File -Force
        }
        elseif (Test-Path -LiteralPath $topLevelPath -PathType Leaf) {
            Get-Item -LiteralPath $topLevelPath -Force
        }
    }

    $records = @(
        $files |
            Sort-Object FullName |
            ForEach-Object {
                $relativePath = $_.FullName.Substring($Root.Length).TrimStart('\')
                [PSCustomObject]@{
                    relativePath = $relativePath.Replace('\', '/')
                    bytes = $_.Length
                    sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
                }
            }
    )
    $fingerprintInput = ($records | ForEach-Object {
        '{0}|{1}|{2}' -f $_.relativePath, $_.bytes, $_.sha256
    }) -join "`n"

    [PSCustomObject]@{
        files = $records
        fileCount = $records.Count
        totalBytes = ($records | Measure-Object -Property bytes -Sum).Sum
        fingerprintSha256 = Get-Sha256Text -Text $fingerprintInput
    }
}

$projectPath = [System.IO.Path]::GetFullPath($ProjectRoot).TrimEnd('\')
$vaultPath = [System.IO.Path]::GetFullPath($VaultRoot).TrimEnd('\')

if (-not (Test-Path -LiteralPath $projectPath -PathType Container)) {
    throw "TIA project directory was not found: $projectPath"
}

if ($vaultPath.Equals($projectPath, [System.StringComparison]::OrdinalIgnoreCase) -or
    $vaultPath.StartsWith($projectPath + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'The version vault must be outside the active TIA project directory.'
}

if ($SetCurrent -and $LifecycleStatus -ne 'approved') {
    throw 'Only an approved version can be set as the current version.'
}

$projectFiles = @(Get-ChildItem -LiteralPath $projectPath -File -Filter '*.ap19')
if ($projectFiles.Count -ne 1) {
    throw "Expected exactly one .ap19 file at the project root; found $($projectFiles.Count)."
}
$projectBaseName = [System.IO.Path]::GetFileNameWithoutExtension($projectFiles[0].Name)
if (-not $projectBaseName.EndsWith(
    '_' + $VersionId,
    [System.StringComparison]::OrdinalIgnoreCase
)) {
    throw @"
VersionId '$VersionId' does not match project file '$($projectFiles[0].Name)'.
Select the exact candidate project root and its matching version id.
"@
}

$snapshotDirectory = Join-Path $vaultPath 'snapshots'
$sourceDirectory = Join-Path (Join-Path $vaultPath 'sources') $VersionId
$archiveDirectory = Join-Path $vaultPath 'archives'
$manifestDirectory = Join-Path $vaultPath 'manifests'
$promotionDirectory = Join-Path $vaultPath 'promotions'
$snapshotPath = Join-Path $snapshotDirectory ($VersionId + '.zip')
$manifestPath = Join-Path $manifestDirectory ($VersionId + '.json')
$currentPath = Join-Path $vaultPath 'current.json'

if (Test-Path -LiteralPath $snapshotPath) {
    throw "Snapshot already exists and will not be overwritten: $snapshotPath"
}
if (Test-Path -LiteralPath $manifestPath) {
    throw "Manifest already exists and will not be overwritten: $manifestPath"
}

$includedNames = @('AdditionalFiles', 'IM', 'src', 'System', 'UserFiles', 'Vci', 'XRef')
$includedPaths = [System.Collections.Generic.List[string]]::new()
foreach ($name in $includedNames) {
    $candidate = Join-Path $projectPath $name
    if (Test-Path -LiteralPath $candidate) {
        $includedPaths.Add($candidate)
    }
}
$includedPaths.Add($projectFiles[0].FullName)

$plan = [PSCustomObject]@{
    Status = 'PLAN'
    VersionId = $VersionId
    LifecycleStatus = $LifecycleStatus
    ProjectRoot = $projectPath
    ProjectFile = $projectFiles[0].FullName
    Snapshot = $snapshotPath
    Manifest = $manifestPath
    SetCurrent = [bool]$SetCurrent
    CurrentPointer = if ($SetCurrent) { $currentPath } else { $null }
    IncludedTopLevelItems = @($includedPaths | ForEach-Object {
        [System.IO.Path]::GetFileName($_)
    })
}

if (-not $PSCmdlet.ShouldProcess(
    $vaultPath,
    "Create immutable snapshot and manifest for $VersionId"
)) {
    return $plan
}

if (@(Get-Process -Name 'Siemens.Automation.Portal' -ErrorAction SilentlyContinue).Count -gt 0) {
    throw 'TIA Portal is running. Close TIA Portal before creating a folder snapshot.'
}

foreach ($directory in @(
    $vaultPath,
    $snapshotDirectory,
    $archiveDirectory,
    $manifestDirectory,
    $promotionDirectory
)) {
    if (-not (Test-Path -LiteralPath $directory)) {
        $null = New-Item -ItemType Directory -Path $directory
    }
}

$sourceInventoryBefore = Get-SourceInventory -Root $projectPath -TopLevelPaths $includedPaths

Compress-Archive `
    -LiteralPath $includedPaths.ToArray() `
    -DestinationPath $snapshotPath `
    -CompressionLevel Optimal

$sourceInventoryAfter = Get-SourceInventory -Root $projectPath -TopLevelPaths $includedPaths
if ($sourceInventoryBefore.fingerprintSha256 -ne $sourceInventoryAfter.fingerprintSha256) {
    throw @"
The source fingerprint changed while the snapshot was being created.
The snapshot must not be promoted: $snapshotPath
"@
}

$sourceCopy = $null
if (-not [string]::IsNullOrWhiteSpace($PlcSourceRoot)) {
    $resolvedSource = [System.IO.Path]::GetFullPath($PlcSourceRoot)
    if (-not (Test-Path -LiteralPath $resolvedSource -PathType Container)) {
        throw "PLC source directory was not found: $resolvedSource"
    }
    if (Test-Path -LiteralPath $sourceDirectory) {
        throw "Versioned source directory already exists: $sourceDirectory"
    }
    $null = New-Item -ItemType Directory -Path $sourceDirectory
    Get-ChildItem -LiteralPath $resolvedSource -Force |
        Copy-Item -Destination $sourceDirectory -Recurse -Force
    $sourceCopy = $sourceDirectory
}

$archiveCopy = $null
$archiveHash = $null
if (-not [string]::IsNullOrWhiteSpace($OfficialArchive)) {
    $resolvedArchive = [System.IO.Path]::GetFullPath($OfficialArchive)
    if (-not (Test-Path -LiteralPath $resolvedArchive -PathType Leaf)) {
        throw "Official archive was not found: $resolvedArchive"
    }
    $archiveCopy = Join-Path $archiveDirectory ([System.IO.Path]::GetFileName($resolvedArchive))
    if (Test-Path -LiteralPath $archiveCopy) {
        throw "Official archive copy already exists and will not be overwritten: $archiveCopy"
    }
    Copy-Item -LiteralPath $resolvedArchive -Destination $archiveCopy
    $archiveHash = (Get-FileHash -LiteralPath $archiveCopy -Algorithm SHA256).Hash
}

$limitations = @(
    'The folder snapshot is not an official TIA Portal archive.',
    'Restore into a new directory and validate offline with TIA Portal V19 before use.',
    'The snapshot excludes transient Logs and TMP data and project-local Backups and CodexArchives.'
)
if ($null -eq $archiveCopy) {
    $limitations += 'An official .zap19 archive has not been recorded for this version.'
}

$snapshotItem = Get-Item -LiteralPath $snapshotPath
$manifest = [ordered]@{
    schemaVersion = 2
    versionId = $VersionId
    lifecycleStatus = $LifecycleStatus
    parentVersionId = if ($ParentVersionId) { $ParentVersionId } else { $null }
    createdLocal = [DateTimeOffset]::Now.ToString('o')
    createdUtc = [DateTimeOffset]::UtcNow.ToString('o')
    tiaVersion = 'V19'
    projectRoot = $projectPath
    projectFile = $projectFiles[0].Name
    projectFileSha256 = (Get-FileHash -LiteralPath $projectFiles[0].FullName -Algorithm SHA256).Hash
    sourceFileCount = $sourceInventoryBefore.fileCount
    sourceBytes = $sourceInventoryBefore.totalBytes
    sourceFingerprintBeforeSha256 = $sourceInventoryBefore.fingerprintSha256
    sourceFingerprintAfterSha256 = $sourceInventoryAfter.fingerprintSha256
    sourceUnchangedDuringSnapshot = $true
    snapshotType = 'OFFLINE_FOLDER_COPY_NON_OFFICIAL'
    snapshotPath = $snapshotPath
    snapshotBytes = $snapshotItem.Length
    snapshotSha256 = (Get-FileHash -LiteralPath $snapshotPath -Algorithm SHA256).Hash
    includedTopLevelItems = @($includedPaths | ForEach-Object {
        [System.IO.Path]::GetFileName($_)
    })
    excludedTopLevelItems = @('Backups', 'CodexArchives', 'Logs', 'TMP')
    plcSourceCopy = $sourceCopy
    officialArchiveCopy = $archiveCopy
    officialArchiveSha256 = $archiveHash
    tiaPortalOpenedByScript = $false
    onlineApisUsed = $false
    limitations = $limitations
}

$manifest | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath $manifestPath -Encoding utf8

$promotionPath = $null
if ($SetCurrent) {
    $previousCurrent = $null
    if (Test-Path -LiteralPath $currentPath -PathType Leaf) {
        $previousCurrent = Get-Content -LiteralPath $currentPath -Raw | ConvertFrom-Json
    }
    $promotion = [ordered]@{
        schemaVersion = 1
        promotedLocal = [DateTimeOffset]::Now.ToString('o')
        promotedUtc = [DateTimeOffset]::UtcNow.ToString('o')
        previousVersionId = if ($previousCurrent) { $previousCurrent.versionId } else { $null }
        versionId = $VersionId
        lifecycleStatus = $LifecycleStatus
        manifestPath = $manifestPath
        snapshotPath = $snapshotPath
        onlineApisUsed = $false
    }
    $promotionName = '{0}-{1}.json' -f (
        [DateTimeOffset]::Now.ToString('yyyyMMddTHHmmssfff'),
        $VersionId
    )
    $promotionPath = Join-Path $promotionDirectory $promotionName
    $promotion | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $promotionPath -Encoding utf8

    $current = [ordered]@{
        schemaVersion = 1
        versionId = $VersionId
        lifecycleStatus = $LifecycleStatus
        manifestPath = $manifestPath
        snapshotPath = $snapshotPath
        promotedLocal = $promotion.promotedLocal
        promotedUtc = $promotion.promotedUtc
    }
    $current | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $currentPath -Encoding utf8
}

[PSCustomObject]@{
    Status = 'PASS'
    VersionId = $VersionId
    LifecycleStatus = $LifecycleStatus
    SourceUnchanged = $true
    SourceFingerprintSha256 = $sourceInventoryAfter.fingerprintSha256
    Snapshot = $snapshotPath
    SnapshotBytes = $snapshotItem.Length
    SnapshotSha256 = $manifest.snapshotSha256
    Manifest = $manifestPath
    SetCurrent = [bool]$SetCurrent
    CurrentPointer = if ($SetCurrent) { $currentPath } else { $null }
    PromotionReceipt = $promotionPath
    PlcSources = $sourceCopy
    OfficialArchive = $archiveCopy
}
