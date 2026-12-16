[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$repositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$failures = [System.Collections.Generic.List[string]]::new()

function Read-RepositoryText {
    param([Parameter(Mandatory)][string]$Path)
    $fullPath = Join-Path $repositoryRoot $Path
    if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) {
        $failures.Add("Required governance file is missing: $Path")
        return ''
    }
    return [System.IO.File]::ReadAllText($fullPath)
}

function Require-Text {
    param(
        [Parameter(Mandatory)][string]$Content,
        [Parameter(Mandatory)][string]$Expected,
        [Parameter(Mandatory)][string]$Location
    )
    if (-not $Content.Contains($Expected, [System.StringComparison]::Ordinal)) {
        $failures.Add("Missing required governance text '$Expected' in $Location")
    }
}

$agents = Read-RepositoryText 'AGENTS.md'
$procedure = Read-RepositoryText 'docs\agent-foundation\fbs-brain-operational-lifecycle.md'
$systemPrompt = Read-RepositoryText 'agent\system-prompt.md'
$taskTemplate = Read-RepositoryText 'agent\task-template.md'
$runTemplate = Read-RepositoryText 'agent\run-report-template.md'
$server = Read-RepositoryText 'services\fbs-brain-mcp\server.py'
$launcher = Read-RepositoryText 'scripts\start-fbs-brain-mcp.cmd'
$configureBrain = Read-RepositoryText 'scripts\configure-fbs-brain-mcp.ps1'
$gitignore = Read-RepositoryText '.gitignore'

foreach ($heading in @(
    '## Development-environment safety gate',
    '## Computer Use workflow',
    '## FBS Brain operational lifecycle',
    '## Mandatory change-request log'
)) {
    Require-Text $agents $heading 'AGENTS.md'
}

$tools = @(
    'brain_create_task',
    'brain_list_tasks',
    'brain_get_task',
    'brain_create_subtask',
    'brain_record_checkpoint',
    'brain_search_context',
    'brain_inspect_memory_queue',
    'brain_deliver_reviewed_memory'
)
foreach ($tool in $tools) {
    Require-Text $agents $tool 'AGENTS.md'
    Require-Text $procedure $tool 'FBS Brain lifecycle procedure'
    Require-Text $server ('"name": "' + $tool + '"') 'FBS Brain MCP contract'
}

foreach ($required in @(
    'never simulate a successful record',
    'current operator authorization',
    'independent-chat resumption',
    'append-only local contingency'
)) {
    Require-Text $agents $required 'AGENTS.md'
}

Require-Text $systemPrompt 'FBS Brain start/resume sequence' 'agent/system-prompt.md'
Require-Text $taskTemplate 'Canonical Brain task ID' 'agent/task-template.md'
Require-Text $runTemplate 'Mem0 delivered receipts' 'agent/run-report-template.md'
Require-Text $gitignore 'logs/brain-contingency/' '.gitignore'
Require-Text $launcher 'FBS_BRAIN_MCP_PYTHON_EXE' 'Brain MCP launcher'
Require-Text $configureBrain 'FBS_BRAIN_MCP_PYTHON_EXE' 'Brain MCP configuration procedure'

$specialistFiles = @(
    'documentos\schlenker\agente-coordenador.md',
    'documentos\schlenker\agente-plc-processo.md',
    'documentos\schlenker\agente-hmi-alarmes.md',
    'documentos\schlenker\agente-redes-dispositivos.md',
    'documentos\schlenker\agente-seguranca-interfaces.md',
    'documentos\schlenker\agente-verificacao-integracao.md'
)
foreach ($path in $specialistFiles) {
    $content = Read-RepositoryText $path
    Require-Text $content 'FBS Brain' $path
    Require-Text $content 'Mem0' $path
}

$architecturePath = Join-Path $repositoryRoot 'config\agents\schlenker-architecture.json'
try {
    $architecture = Get-Content -LiteralPath $architecturePath -Raw | ConvertFrom-Json
    if ($architecture.schemaVersion -lt 2) {
        $failures.Add('Agent architecture schema does not include continuity governance.')
    }
    $declaredTools = @($architecture.continuity.toolContract)
    foreach ($tool in $tools) {
        if ($tool -notin $declaredTools) {
            $failures.Add("Agent architecture omits Brain tool: $tool")
        }
    }
    if ($architecture.continuity.governance.independentChatResumption -ne 'pending-real-test') {
        $failures.Add('Independent-chat resumption must remain pending until a real separate-chat test passes.')
    }
}
catch {
    $failures.Add("Unable to validate agent architecture JSON: $($_.Exception.Message)")
}

foreach ($scriptPath in @(
    'scripts\write-brain-contingency-checkpoint.ps1',
    'scripts\write-brain-contingency-receipt.ps1'
)) {
    $null = Read-RepositoryText $scriptPath
}

if ($failures.Count -gt 0) {
    $failures | ForEach-Object { Write-Error $_ -ErrorAction Continue }
    throw "Agent governance validation failed with $($failures.Count) issue(s)."
}

[pscustomobject]@{
    Status = 'PASS'
    BrainTools = $tools.Count
    SpecialistInstructions = $specialistFiles.Count
    RemoteSequenceEnforced = $false
    IndependentChatResumptionProven = $false
}
