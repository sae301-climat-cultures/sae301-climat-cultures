# Crée une issue GitHub par ligne de backlog/backlog.csv, avec labels et jalons.
# Relançable sans risque : une issue déjà créée (même titre) est ignorée.
# Usage : powershell -ExecutionPolicy Bypass -File scripts\creer_issues.ps1
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # accents corrects dans les sorties de gh
Set-Location (Split-Path $PSScriptRoot -Parent)

# Lance une commande externe et s'arrête si elle échoue.
# (On n'utilise pas ErrorActionPreference = Stop : Git écrit des avertissements
#  sur stderr, ce qui arrêterait Windows PowerShell 5.1 à tort.)
function Run {
    $cmd = $args[0]; $reste = @($args | Select-Object -Skip 1)
    & $cmd @reste
    if ($LASTEXITCODE -ne 0) { Write-Host "ÉCHEC : $($args -join ' ')" -ForegroundColor Red; exit 1 }
}

$depot = gh repo view --json nameWithOwner -q .nameWithOwner
if ($LASTEXITCODE -ne 0 -or -not $depot) { Write-Host "Aucun dépôt GitHub associé à ce dossier." -ForegroundColor Red; exit 1 }
Write-Host "Dépôt : $depot"

$lignes = Import-Csv -Path "backlog\backlog.csv" -Delimiter ";" -Encoding UTF8

# Labels (--force : crée ou met à jour)
$labels = @{ "tâche"="0E8A16"; "story"="1D76DB"; "MVP"="B60205"; "après MVP"="C5DEF5"; "DEV"="5319E7"; "DATA"="FBCA04" }
foreach ($l in $labels.GetEnumerator()) { Run gh label create $l.Key --color $l.Value --force }
foreach ($f in ($lignes.feature | Sort-Object -Unique)) { Run gh label create $f --color "D4C5F9" --force }

# Jalons J2.1 à J2.4
$existants = gh api "repos/$depot/milestones?state=all&per_page=100" | ConvertFrom-Json
foreach ($j in ($lignes.jalon | Where-Object { $_ } | Sort-Object -Unique)) {
    if (-not ($existants | Where-Object { $_.title -eq $j })) { Run gh api "repos/$depot/milestones" -f "title=$j" }
}

# Issues déjà présentes, pour ne rien créer en double
$deja = @((gh issue list --state all --limit 1000 --json title | ConvertFrom-Json) | ForEach-Object { $_.title })

$n = 0
foreach ($l in $lignes) {
    $titre = "[$($l.id)] $($l.titre)"
    if ($deja -contains $titre) { Write-Host "déjà là : $titre"; continue }

    $lab = @()
    $lab += $(if ($l.type -eq "tache") { "tâche" } else { "story" })
    $lab += $(if ($l.priorite -eq "MVP") { "MVP" } else { "après MVP" })
    $lab += $l.feature
    $lab += ($l.pole -split "\+")
    $corps = "$($l.description)`n`n---`nID backlog : $($l.id) · Feature : $($l.feature) · Priorité : $($l.priorite) · Pôle : $($l.pole)"

    $a = @("issue", "create", "--title", $titre, "--body", $corps, "--label", ($lab -join ","))
    if ($l.jalon) { $a += @("--milestone", $l.jalon) }
    Run gh @a
    $n++
    Start-Sleep -Milliseconds 800   # évite la limite anti-abus de GitHub
}
Write-Host "$n issue(s) créée(s)." -ForegroundColor Green
