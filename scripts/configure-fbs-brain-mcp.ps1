[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$ConfigPath = 'C:\Users\berna\.codex\config.toml',
    [string]$BaseUrl,
    [switch]$Enable,
    [switch]$UpdateExisting
)

$ErrorActionPreference = 'Stop'

$resolvedConfig = [System.IO.Path]::GetFullPath($ConfigPath)
$expectedRoot = [System.IO.Path]::GetFullPath('C:\Users\berna\.codex')
if (-not $resolvedConfig.StartsWith(
    $expectedRoot.TrimEnd('\') + '\',
    [System.StringComparison]::OrdinalIgnoreCase
)) {
    throw 'The Codex configuration path must remain inside C:\Users\berna\.codex.'
}
if (-not (Test-Path -LiteralPath $resolvedConfig -PathType Leaf)) {
    throw "Codex configuration does not exist: $resolvedConfig"
}
if ($Enable -and -not $BaseUrl) {
    throw 'BaseUrl is required before enabling the Brain MCP server.'
}
if ($BaseUrl) {
    $uri = [uri]$BaseUrl
    $loopback = $uri.IsLoopback
    if ($uri.Scheme -ne 'https' -and -not ($uri.Scheme -eq 'http' -and $loopback)) {
        throw 'BaseUrl must use HTTPS, except for loopback-only local tests.'
    }
    if ($uri.UserInfo -or $uri.Query -or $uri.Fragment) {
        throw 'BaseUrl must not contain credentials, query parameters, or a fragment.'
    }
}

$utf8 = [System.Text.UTF8Encoding]::new($false)
$current = [System.IO.File]::ReadAllText($resolvedConfig, $utf8)
if (-not $UpdateExisting -and $current -match '(?m)^\[mcp_servers\.fbs-brain\]\s*$') {
    throw 'The FBS Brain MCP configuration already exists; no file was changed.'
}

$timestamp = [datetimeoffset]::Now.ToString('yyyyMMddTHHmmsszzz').Replace(':', '')
$backup = "$resolvedConfig.pre-fbs-brain-$timestamp.bak"
$enabledText = if ($Enable) { 'true' } else { 'false' }
$block = @"

[mcp_servers.fbs-brain]
command = 'cmd.exe'
args = ["/d", "/c", "C:\\www\\Schlenker\\scripts\\start-fbs-brain-mcp.cmd"]
enabled = $enabledText
startup_timeout_sec = 30
tool_timeout_sec = 30

[mcp_servers.fbs-brain.env]
FBS_BRAIN_MCP_CREDENTIAL_TARGET = "FBS-Brain-MCP/Schlenker/Codex-Laptop"
"@
if ($BaseUrl) {
    $escapedUrl = $BaseUrl.Replace('\', '\\').Replace('"', '\"')
    $block += "FBS_BRAIN_MCP_BASE_URL = `"$escapedUrl`"`n"
}

if ($PSCmdlet.ShouldProcess($resolvedConfig, 'Back up and add the FBS Brain MCP configuration')) {
    [System.IO.File]::Copy($resolvedConfig, $backup, $false)
    $temporary = "$resolvedConfig.fbs-brain.tmp"
    try {
        if ($UpdateExisting) {
            $pattern = '(?ms)\r?\n\[mcp_servers\.fbs-brain\].*\z'
            if ($current -notmatch $pattern) {
                throw 'The existing FBS Brain MCP block was not found at the end of the configuration.'
            }
            $current = [regex]::Replace($current, $pattern, '')
        }
        [System.IO.File]::WriteAllText(
            $temporary,
            $current.TrimEnd("`r", "`n") + "`r`n" + $block,
            $utf8
        )
        [System.IO.File]::Move($temporary, $resolvedConfig, $true)
    }
    finally {
        if (Test-Path -LiteralPath $temporary) {
            Remove-Item -LiteralPath $temporary -Force
        }
    }
}

[pscustomobject]@{
    ConfigPath = $resolvedConfig
    BackupPath = $backup
    BrainEnabled = [bool]$Enable
    BaseUrlConfigured = [bool]$BaseUrl
    ExistingBrainBlockUpdated = [bool]$UpdateExisting
    ExistingServersPreserved = @('node_repl', 'tia-portal')
}
