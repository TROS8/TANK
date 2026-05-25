param(
  [string]$ApiKey = $env:OBSIDIAN_API_KEY,
  [string]$BaseUrl = "https://127.0.0.1:27124",
  [string]$VaultFolder = "Devlog",
  [string]$ProjectPath = (Get-Location).Path,
  [string]$NoteDate = (Get-Date -Format "yyyy-MM-dd"),
  [string]$TitlePrefix = "Devlog",
  [string]$WhatIChanged = "",
  [switch]$InsecureTls
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($ApiKey)) {
  throw "Missing API key. Pass -ApiKey or set OBSIDIAN_API_KEY."
}

if (-not (Test-Path -LiteralPath $ProjectPath)) {
  throw "Project path does not exist: $ProjectPath"
}

$dateStamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$notePath = "$VaultFolder/$NoteDate.md"
$projectName = Split-Path -Leaf $ProjectPath

function Invoke-ObsidianApi {
  param(
    [Parameter(Mandatory = $true)][string]$Method,
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$ContentType,
    [object]$Body = $null
  )

  $headers = @{
    Authorization = "Bearer $ApiKey"
  }

  $params = @{
    Method = $Method
    Uri = $Url
    Headers = $headers
  }

  if ($PSBoundParameters.ContainsKey("ContentType") -and -not [string]::IsNullOrWhiteSpace([string]$ContentType)) {
    $params.ContentType = $ContentType
  }

  if ($PSBoundParameters.ContainsKey("Body") -and $null -ne $Body) {
    $params.Body = $Body
  }

  $oldCallback = $null
  $callbackChanged = $false
  if ($InsecureTls) {
    if ($PSVersionTable.PSVersion.Major -ge 7) {
      $params.SkipCertificateCheck = $true
    } else {
      $oldCallback = [System.Net.ServicePointManager]::ServerCertificateValidationCallback
      [System.Net.ServicePointManager]::ServerCertificateValidationCallback = { $true }
      $callbackChanged = $true
    }
  }

  try {
    Invoke-RestMethod @params
  } finally {
    if ($callbackChanged) {
      [System.Net.ServicePointManager]::ServerCertificateValidationCallback = $oldCallback
    }
  }
}

function Invoke-ObsidianApiWithHttpFallback {
  param(
    [Parameter(Mandatory = $true)][string]$Method,
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$ContentType,
    [object]$Body = $null
  )

  $invokeParams = @{
    Method = $Method
    Url = $Url
  }
  if (-not [string]::IsNullOrWhiteSpace($ContentType)) {
    $invokeParams.ContentType = $ContentType
  }
  if ($null -ne $Body) {
    $invokeParams.Body = $Body
  }

  try {
    return Invoke-ObsidianApi @invokeParams
  } catch {
    if (-not $InsecureTls) {
      throw
    }

    $msg = "$($_.Exception.Message)"
    $looksLikeTlsIssue = ($msg -match "Error inesperado de envío") -or ($msg -match "Could not create SSL/TLS secure channel")
    if (-not $looksLikeTlsIssue) {
      throw
    }

    $httpUrl = $Url -replace "^https://127\.0\.0\.1:27124", "http://127.0.0.1:27123"
    if ($httpUrl -eq $Url) {
      throw
    }

    $invokeParams.Url = $httpUrl
    try {
      return Invoke-ObsidianApi @invokeParams
    } catch {
      throw "HTTPS failed and HTTP fallback also failed. Enable 'HTTP server' in Obsidian plugin settings and verify port 27123."
    }
  }
}

function Get-GitContext {
  param([string]$Path)

  $context = [ordered]@{
    IsRepo = $false
    Branch = ""
    LastCommit = ""
    ChangedFiles = @()
  }

  $insideRepo = $null
  try {
    $insideRepo = git -C $Path rev-parse --is-inside-work-tree 2>$null
  } catch {}

  if ($insideRepo -ne "true") {
    return $context
  }

  $context.IsRepo = $true

  try {
    $context.Branch = (git -C $Path rev-parse --abbrev-ref HEAD 2>$null).Trim()
  } catch {}

  try {
    $context.LastCommit = (git -C $Path log -1 --pretty=format:"%h %s (%ci)" 2>$null).Trim()
  } catch {}

  try {
    $context.ChangedFiles = @(git -C $Path status --porcelain 2>$null | ForEach-Object {
      if ($_.Length -ge 4) { $_.Substring(3).Trim() }
    } | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
  } catch {}

  return $context
}

$git = Get-GitContext -Path $ProjectPath

$changedFilesSection = ""
if ($git.IsRepo -and $git.ChangedFiles.Count -gt 0) {
  $changedFilesSection = ($git.ChangedFiles | ForEach-Object { "- $_" }) -join "`n"
} elseif ($git.IsRepo) {
  $changedFilesSection = "- No working tree changes detected."
} else {
  $changedFilesSection = "- Git repository not detected in this path."
}

$manualSection = if ([string]::IsNullOrWhiteSpace($WhatIChanged)) {
  "- (Add your summary here)"
} else {
  "- $WhatIChanged"
}

$entry = @"
## $dateStamp
Project: $projectName
Path: $ProjectPath
Branch: $($git.Branch)
Last commit: $($git.LastCommit)

### What I changed
$manualSection

### Files touched
$changedFilesSection

"@

$escapedNotePath = [uri]::EscapeDataString($notePath).Replace("%2F", "/")
$noteUrl = "$BaseUrl/vault/$escapedNotePath"

$current = $null
try {
  $current = Invoke-ObsidianApiWithHttpFallback -Method "GET" -Url $noteUrl
} catch {
  $statusCode = $null
  if ($_.Exception -and ($_.Exception.PSObject.Properties.Name -contains "Response")) {
    $resp = $_.Exception.Response
    if ($resp -and ($resp.PSObject.Properties.Name -contains "StatusCode")) {
      $statusCode = [int]$resp.StatusCode
    }
  }

  if ($statusCode -eq 404) {
    $current = $null
  } elseif ($statusCode -eq 401) {
    throw "Unauthorized (401). Check your API key and ensure it is stored without the 'Bearer ' prefix."
  } else {
    throw "Could not read note '$notePath'. Error: $($_.Exception.Message)"
  }
}

if ($null -eq $current) {
  $title = "# $TitlePrefix $NoteDate"
  $content = "$title`n`n$entry"
  Invoke-ObsidianApiWithHttpFallback -Method "PUT" -Url $noteUrl -ContentType "text/plain; charset=utf-8" -Body $content | Out-Null
  Write-Output "Created $notePath"
} else {
  Invoke-ObsidianApiWithHttpFallback -Method "POST" -Url $noteUrl -ContentType "text/plain; charset=utf-8" -Body "`n$entry" | Out-Null
  Write-Output "Updated $notePath"
}
