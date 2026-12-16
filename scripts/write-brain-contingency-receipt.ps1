[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string]$LocalDigest,

    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F-]{36}$')]
    [string]$BrainTaskId,

    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-fA-F-]{36}$')]
    [string]$BrainCheckpointId
)

$ErrorActionPreference = 'Stop'
$repositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$pendingPath = Join-Path $repositoryRoot "logs\brain-contingency\pending\$LocalDigest.json"
$receiptDirectory = Join-Path $repositoryRoot 'logs\brain-contingency\receipts'
$receiptPath = Join-Path $receiptDirectory "$LocalDigest.json"

if (-not (Test-Path -LiteralPath $pendingPath -PathType Leaf)) {
    throw "Pending contingency item was not found: $LocalDigest"
}
if (Test-Path -LiteralPath $receiptPath -PathType Leaf) {
    throw "A reconciliation receipt already exists: $LocalDigest"
}

$receipt = [ordered]@{
    schemaVersion = 1
    localDigest = $LocalDigest
    brainTaskId = $BrainTaskId.ToLowerInvariant()
    brainCheckpointId = $BrainCheckpointId.ToLowerInvariant()
    reconciledAt = [datetimeoffset]::Now.ToString('o')
}

if ($PSCmdlet.ShouldProcess($receiptPath, 'Write append-only Brain reconciliation receipt')) {
    $null = New-Item -ItemType Directory -Path $receiptDirectory -Force
    $temporary = "$receiptPath.tmp"
    try {
        [System.IO.File]::WriteAllText(
            $temporary,
            ($receipt | ConvertTo-Json -Depth 4),
            [System.Text.UTF8Encoding]::new($false)
        )
        [System.IO.File]::Move($temporary, $receiptPath, $false)
    }
    finally {
        if (Test-Path -LiteralPath $temporary) {
            Remove-Item -LiteralPath $temporary -Force
        }
    }
}

[pscustomobject]@{ Status = 'RECONCILED'; Digest = $LocalDigest; Path = $receiptPath }
