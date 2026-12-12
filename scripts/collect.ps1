[CmdletBinding()]
param(
    [Parameter(Mandatory=$true, Position=0)]
    [ValidateSet('Start','Status','Stop','Resume','ReviewQueue','RecoverAfterReboot')][string]$Command,
    [string]$Plan,
    [ValidateRange(1,2000)][int]$Limit,
    [ValidateSet(1,2)][int]$Workers
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$python=(Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$action=switch ($Command) {
    'ReviewQueue' { 'review-queue' }
    'RecoverAfterReboot' { 'recover-after-reboot' }
    default { $Command.ToLowerInvariant() }
}
$arguments=@('-m','ci_demo.collection_worker',$action)
if ($PSBoundParameters.ContainsKey('Plan')) { $arguments+=@('--plan',$Plan) }
if ($PSBoundParameters.ContainsKey('Limit')) { $arguments+=@('--limit',"$Limit") }
if ($PSBoundParameters.ContainsKey('Workers')) { $arguments+=@('--workers',"$Workers") }
Push-Location -LiteralPath $projectRoot
try {
    & $python @arguments
    if ($LASTEXITCODE -ne 0) { throw "Collection command stopped (exit $LASTEXITCODE)." }
} finally { Pop-Location }
