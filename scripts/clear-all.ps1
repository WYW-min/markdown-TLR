$ErrorActionPreference = "Stop"

$rootDir = Split-Path -Parent $PSScriptRoot

function Clear-Directory {
    param(
        [Parameter(Mandatory = $true)]
        [string]$TargetDir
    )

    if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) {
        Write-Host "Skip (not found): $TargetDir"
        return
    }

    Get-ChildItem -LiteralPath $TargetDir -Force | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Recurse -Force
    }

    Write-Host "Cleared: $TargetDir"
}

function Clear-DataDirectory {
    param(
        [Parameter(Mandatory = $true)]
        [string]$TargetDir
    )

    if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) {
        Write-Host "Skip (not found): $TargetDir"
        return
    }

    Get-ChildItem -LiteralPath $TargetDir -Force | Where-Object {
        $_.Name -ne "in"
    } | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Recurse -Force
    }

    Write-Host "Cleared (kept data/in): $TargetDir"
}

Clear-DataDirectory -TargetDir (Join-Path $rootDir "data")
Clear-Directory -TargetDir (Join-Path $rootDir "logs")

Write-Host "Done."