# Lance l'API puis le tableau de bord, chacun dans sa fenêtre.
#   .\lancer_tableau.ps1
$racine = $PSScriptRoot
$python = Join-Path $racine '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { Write-Host "ERREUR : $python introuvable." -ForegroundColor Red; exit 1 }

function Test-Url([string]$Url) {
    try { return (Invoke-WebRequest $Url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { return $false }
}
function Start-Fenetre([string]$Arguments) {
    # -LiteralPath et les apostrophes : le chemin du dépôt peut contenir des espaces
    $commande = "Set-Location -LiteralPath '$racine'; & '$python' $Arguments"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', "`"$commande`""
}

if (-not (Test-Url 'http://localhost:11434/api/tags')) {
    Write-Host "ATTENTION : Ollama ne répond pas ; le RAG ne pourra pas rédiger de réponse." -ForegroundColor Yellow
}
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "Port 8000 déjà occupé : l'API n'est pas relancée."
} else {
    Start-Fenetre '-m uvicorn api.main:app --port 8000'
    Write-Host "Démarrage de l'API (30 s à 2 min)..."
    for ($i = 0; $i -lt 60 -and -not (Test-Url 'http://localhost:8000/health'); $i++) { Start-Sleep 2 }
    if (-not (Test-Url 'http://localhost:8000/health')) {
        Write-Host "ERREUR : l'API ne répond pas. Lire sa fenêtre." -ForegroundColor Red; exit 1
    }
    Write-Host "API prête."
}
Start-Fenetre '-m streamlit run dashboard\app.py --server.port 8503'
Write-Host "Tableau de bord : http://localhost:8503"
