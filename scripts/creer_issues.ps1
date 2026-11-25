# Crée une issue GitHub par ligne de backlog/backlog.csv (labels, jalons) et l'ajoute
# au Project GitHub "Backlog", colonne "Backlog". Relançable sans doublon.
# Prérequis (une fois) : gh auth refresh -s project
# Usage, depuis la racine du dépôt, sur la branche qui contient backlog/backlog.csv :
#   powershell -ExecutionPolicy Bypass -File scripts\creer_issues.ps1
param(
    [string]$Projet = "Backlog",     # titre du Project GitHub
    [string]$Colonne = "Backlog"     # valeur du champ Status à donner aux nouvelles cartes
)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location (Split-Path $PSScriptRoot -Parent)

function Run {
    $cmd = $args[0]; $reste = @($args | Select-Object -Skip 1)
    & $cmd @reste
    if ($LASTEXITCODE -ne 0) { Write-Host "ÉCHEC : $($args -join ' ')" -ForegroundColor Red; exit 1 }
}
function Sortie {   # lance une commande et renvoie sa sortie, s'arrête si elle échoue
    $cmd = $args[0]; $reste = @($args | Select-Object -Skip 1)
    $out = & $cmd @reste
    if ($LASTEXITCODE -ne 0) { Write-Host "ÉCHEC : $($args -join ' ')" -ForegroundColor Red; exit 1 }
    return $out
}

if (-not (Test-Path "backlog\backlog.csv")) {
    Write-Host "backlog\backlog.csv introuvable : fais d'abord  git checkout feature/j2-backlog" -ForegroundColor Red; exit 1
}

$depot = Sortie gh repo view --json nameWithOwner -q .nameWithOwner
$owner = $depot.Split("/")[0]
Write-Host "Dépôt : $depot"

# ---- Project GitHub
$projets = (Sortie gh project list --owner $owner --format json --limit 50 | ConvertFrom-Json).projects
$p = $projets | Where-Object { $_.title -eq $Projet } | Select-Object -First 1
if (-not $p) {
    Write-Host "Project « $Projet » introuvable chez $owner. Si gh refuse l'accès : gh auth refresh -s project" -ForegroundColor Red; exit 1
}
$champs = (Sortie gh project field-list $p.number --owner $owner --format json --limit 50 | ConvertFrom-Json).fields
$status = $champs | Where-Object { $_.name -eq "Status" } | Select-Object -First 1
$option = $status.options | Where-Object { $_.name -eq $Colonne } | Select-Object -First 1
if (-not $option) { Write-Host "Colonne « $Colonne » introuvable dans le champ Status." -ForegroundColor Red; exit 1 }
Write-Host "Project : $($p.title) (n°$($p.number)), colonne : $Colonne"

# ---- Labels et jalons
$lignes = Import-Csv -Path "backlog\backlog.csv" -Delimiter ";" -Encoding UTF8
$labels = @{ "tâche"="0E8A16"; "story"="1D76DB"; "MVP"="B60205"; "après MVP"="C5DEF5"; "DEV"="5319E7"; "DATA"="FBCA04" }
foreach ($l in $labels.GetEnumerator()) { Run gh label create $l.Key --color $l.Value --force | Out-Null }
foreach ($f in ($lignes.feature | Sort-Object -Unique)) { Run gh label create $f --color "D4C5F9" --force | Out-Null }
$existants = Sortie gh api "repos/$depot/milestones?state=all&per_page=100" | ConvertFrom-Json
foreach ($j in ($lignes.jalon | Where-Object { $_ } | Sort-Object -Unique)) {
    if (-not ($existants | Where-Object { $_.title -eq $j })) { Run gh api "repos/$depot/milestones" -f "title=$j" | Out-Null }
}

# ---- Issues déjà présentes (titre -> url)
$deja = @{}
foreach ($i in (Sortie gh issue list --state all --limit 1000 --json "title,url" | ConvertFrom-Json)) { $deja[$i.title] = $i.url }

# ---- Cartes déjà sur le tableau (pour ne jamais déplacer une carte existante)
function Lister-Cartes {
    $table = @{}
    $items = (Sortie gh project item-list $p.number --owner $owner --format json --limit 1000 | ConvertFrom-Json).items
    foreach ($it in $items) { if ($it.content.url) { $table[$it.content.url] = $it.id } }
    return $table
}
$surTableau = Lister-Cartes

# ---- Création et ajout au Project
$n = 0
foreach ($l in $lignes) {
    $titre = "[$($l.id)] $($l.titre)"
    if ($deja.ContainsKey($titre)) {
        $url = $deja[$titre]
        Write-Host "déjà là : $titre"
    } else {
        $lab = @()
        $lab += $(if ($l.type -eq "tache") { "tâche" } else { "story" })
        $lab += $(if ($l.priorite -eq "MVP") { "MVP" } else { "après MVP" })
        $lab += $l.feature
        $lab += ($l.pole -split "\+")
        $corps = "$($l.description)`n`n---`nID backlog : $($l.id) · Feature : $($l.feature) · Priorité : $($l.priorite) · Pôle : $($l.pole)"
        $a = @("issue", "create", "--title", $titre, "--body", $corps, "--label", ($lab -join ","))
        if ($l.jalon) { $a += @("--milestone", $l.jalon) }
        $url = (Sortie gh @a | Select-Object -Last 1).Trim()
        $n++
        Write-Host "créée : $titre"
    }
    # Ajout au tableau, colonne Backlog, seulement si la carte n'y était pas avant ce lancement.
    # Si un workflow « ajout automatique » du Project l'a déjà ajoutée, on récupère la carte.
    if (-not $surTableau.ContainsKey($url)) {
        $out = (gh project item-add $p.number --owner $owner --url $url --format json 2>&1 | Out-String)
        if ($LASTEXITCODE -eq 0) {
            $itemId = ($out | ConvertFrom-Json).id
        } elseif ($out -match "already exists") {
            Start-Sleep -Seconds 2
            $itemId = (Lister-Cartes)[$url]
            if (-not $itemId) { Write-Host "Carte introuvable pour $url" -ForegroundColor Red; exit 1 }
        } else {
            Write-Host "ÉCHEC : gh project item-add ($url)`n$out" -ForegroundColor Red; exit 1
        }
        Run gh project item-edit --id $itemId --project-id $p.id --field-id $status.id --single-select-option-id $option.id | Out-Null
        $surTableau[$url] = $itemId
    }
    Start-Sleep -Milliseconds 800   # évite la limite anti-abus de GitHub
}
Write-Host "$n issue(s) créée(s). Nouvelles cartes rangées dans « $Projet » / $Colonne ; les cartes existantes n'ont pas bougé." -ForegroundColor Green