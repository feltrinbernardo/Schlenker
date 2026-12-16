[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$TaskId,

    [Parameter(Mandatory)]
    [ValidateNotNullOrEmpty()]
    [string]$Summary,

    [Parameter(Mandatory)]
    [ValidateNotNullOrEmpty()]
    [string]$NextAction,

    [Parameter(Mandatory)]
    [ValidateSet('planned', 'in_progress', 'blocked', 'ready_for_review', 'completed', 'cancelled')]
    [string]$Status,

    [ValidateSet('internal', 'restricted')]
    [string]$Sensitivity = 'restricted',

    [string]$Blocker,

    [string[]]$Evidence = @(),

    [Parameter(Mandatory)]
    [ValidateNotNullOrEmpty()]
    [string]$FailureReason
)

$ErrorActionPreference = 'Stop'

$valuesToInspect = @($TaskId, $Summary, $NextAction, $Blocker, $FailureReason) + $Evidence
$forbiddenPattern = '(?i)(password|passwd|secret|token|api[ _-]?key|authorization\s*:|bearer\s+[a-z0-9._~-])'
foreach ($value in $valuesToInspect) {
    if ($value -and ($value -match $forbiddenPattern -or $value -match '://[^/\s]+@')) {
        throw 'Contingency content resembles a credential or embedded URL secret and was refused.'
    }
}

if ($TaskId -and $TaskId -notmatch '^[0-9a-fA-F-]{36}$') {
    throw 'TaskId must be a canonical UUID when supplied.'
}

$canonical = [ordered]@{
    schemaVersion = 1
    taskId = if ($TaskId) { $TaskId.ToLowerInvariant() } else { $null }
    summary = $Summary.Trim()
    nextAction = $NextAction.Trim()
    status = $Status
    sensitivity = $Sensitivity
    blocker = if ($Blocker) { $Blocker.Trim() } else { $null }
    evidence = @($Evidence | Where-Object { $_ } | ForEach-Object { $_.Trim() } | Sort-Object -Unique)
    failureReason = $FailureReason.Trim()
}
$canonicalJson = $canonical | ConvertTo-Json -Depth 6 -Compress
$sha = [System.Security.Cryptography.SHA256]::HashData(
    [System.Text.Encoding]::UTF8.GetBytes($canonicalJson)
)
$digest = [Convert]::ToHexString($sha).ToLowerInvariant()

$repositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$pendingDirectory = Join-Path $repositoryRoot 'logs\brain-contingency\pending'
$receiptDirectory = Join-Path $repositoryRoot 'logs\brain-contingency\receipts'
$pendingPath = Join-Path $pendingDirectory "$digest.json"
$receiptPath = Join-Path $receiptDirectory "$digest.json"

if (Test-Path -LiteralPath $receiptPath -PathType Leaf) {
    throw "Contingency item is already reconciled: $digest"
}
if (Test-Path -LiteralPath $pendingPath -PathType Leaf) {
    [pscustomobject]@{ Status = 'DUPLICATE'; Digest = $digest; Path = $pendingPath }
    return
}

$record = [ordered]@{
    schemaVersion = 1
    localDigest = $digest
    createdAt = [datetimeoffset]::Now.ToString('o')
    canonicalContent = $canonical
}

if ($PSCmdlet.ShouldProcess($pendingPath, 'Write append-only Brain contingency checkpoint')) {
    $null = New-Item -ItemType Directory -Path $pendingDirectory -Force
    $temporary = "$pendingPath.tmp"
    try {
        [System.IO.File]::WriteAllText(
            $temporary,
            ($record | ConvertTo-Json -Depth 8),
            [System.Text.UTF8Encoding]::new($false)
        )
        [System.IO.File]::Move($temporary, $pendingPath, $false)
    }
    finally {
        if (Test-Path -LiteralPath $temporary) {
            Remove-Item -LiteralPath $temporary -Force
        }
    }
}

[pscustomobject]@{ Status = 'PENDING'; Digest = $digest; Path = $pendingPath }
