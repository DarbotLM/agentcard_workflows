[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$repo = 'DarbotLM/agentcard_workflows'
$remote = "https://github.com/$repo.git"

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    $value = & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program $($Arguments[0]) failed ($LASTEXITCODE)." }
    $value
}
function Read-GitHub([string]$Endpoint) {
    $value = & gh api $Endpoint 2>&1
    if ($LASTEXITCODE -eq 0) { return (($value -join [Environment]::NewLine) | ConvertFrom-Json) }
    if ("$value" -match 'HTTP 404') { return $null }
    throw "$value"
}

$login = Invoke-Checked gh @('api','user','--jq','.login')
Write-Host "Authenticated on GitHub as $login."
if (!(Test-Path -LiteralPath '.git')) {
    Invoke-Checked git @('init','-b','main')
    $source = @('.github','.gitignore','README.md','requirements-dev.txt','build.py','captures.json','db','dist','drizzle','expansion.json','gallery-scope.json','original-screenshots','page.html','tests','tools','worker','workflows.json')
    Invoke-Checked git (@('add','--') + $source)
    Invoke-Checked git @('commit','-m','Build workflow AgentCards gallery and Pages pipeline')
}
$branch = Invoke-Checked git @('branch','--show-current')
if ($branch -ne 'main') { throw 'Publish from main.' }
if (Invoke-Checked git @('status','--porcelain')) { throw 'Commit the intended changes before publishing.' }
$info = Read-GitHub "repos/$repo"
if (!$info) {
    Invoke-Checked gh @('repo','create',$repo,'--private','--description','Copilot Studio workflow gallery and card feedback')
}
if ($info -and !$info.has_issues) {
    Invoke-Checked gh @('api','-X','PATCH',"repos/$repo",'-F','has_issues=true','--silent')
}
# Push only by fast-forward. Use the active gh login for this command.
Invoke-Checked git @('-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push',$remote,'HEAD:refs/heads/main')
$pages = Read-GitHub "repos/$repo/pages"
if (!$pages) {
    Invoke-Checked gh @('api','-X','POST',"repos/$repo/pages",'-f','build_type=workflow','--silent')
} elseif ($pages.build_type -ne 'workflow') {
    Invoke-Checked gh @('api','-X','PUT',"repos/$repo/pages",'-f','build_type=workflow','--silent')
}
Invoke-Checked gh @('variable','set','PUBLISH_GITHUB_PAGES','--repo',$repo,'--body','true')
$sha = Invoke-Checked git @('rev-parse','HEAD')
$runArgs = @('run','list','--repo',$repo,'--workflow','pages.yml','--branch','main','--commit',$sha,'--limit','10','--json','databaseId,status,conclusion')
$runs = @( (Invoke-Checked gh $runArgs) | ConvertFrom-Json | ForEach-Object { $_ } )
$run = $null
if (!$run) {
    $prior = @($runs | ForEach-Object databaseId)
    Invoke-Checked gh @('workflow','run','pages.yml','--repo',$repo,'--ref','main')
    for ($i=0; $i -lt 20 -and !$run; $i++) {
        Start-Sleep -Seconds 3
        $runs = @( (Invoke-Checked gh $runArgs) | ConvertFrom-Json | ForEach-Object { $_ } )
        $run = $runs | Where-Object { $_.databaseId -notin $prior } | Select-Object -First 1
    }
}
if (!$run) { throw 'No matching Pages workflow run appeared for this commit.' }
if ($run.status -ne 'completed') {
    Invoke-Checked gh @('run','watch',[string]$run.databaseId,'--repo',$repo,'--exit-status')
}
$env:GITHUB_SHA = $sha
Invoke-Checked node @('tools/release.mjs','verify','https://darbotlm.github.io/agentcard_workflows/')
Write-Host "Published and verified https://darbotlm.github.io/agentcard_workflows/ at $sha."
