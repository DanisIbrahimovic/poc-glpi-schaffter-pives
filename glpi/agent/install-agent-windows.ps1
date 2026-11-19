# Installation de GLPI Agent 1.21 sur win-client-01 – MSI officiel en ligne de commande silencieuse
# (même commande qu'un déploiement par GPO / script de démarrage).
# À lancer en administrateur depuis le CD « POC-AGENT » : powershell -ExecutionPolicy Bypass -File D:\install-agent-windows.ps1
# Le CD contient aussi : ca.crt (CA du labo) et agent.json (tag + identifiants d'agent).
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Start-Transcript -Path C:\Windows\Temp\install-glpi-agent.log -Append
$cfg = Get-Content "$here\agent.json" -Raw | ConvertFrom-Json
$V = '1.21'
$msi = "C:\Windows\Temp\GLPI-Agent-$V-x64.msi"

Write-Host '### 1. CA du labo : magasin Windows + fichier pour l agent'
Import-Certificate -FilePath "$here\ca.crt" -CertStoreLocation Cert:\LocalMachine\Root | Out-Null
New-Item -ItemType Directory -Force C:\ProgramData\SchaffterPives | Out-Null
Copy-Item "$here\ca.crt" C:\ProgramData\SchaffterPives\schaffter-lab-ca.crt -Force

Write-Host '### 2. Telechargement du MSI officiel + verification SHA-256'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$base = "https://github.com/glpi-project/glpi-agent/releases/download/$V"
Invoke-WebRequest "$base/GLPI-Agent-$V-x64.msi" -OutFile $msi -UseBasicParsing
# GitHub sert ce fichier en application/octet-stream : PowerShell 5.1 renverrait des octets -> on passe par un fichier
$sumFile = "C:\Windows\Temp\glpi-agent-$V.sha256"
Invoke-WebRequest "$base/glpi-agent-$V.sha256" -OutFile $sumFile -UseBasicParsing
$line = Get-Content $sumFile | Where-Object { $_ -match "GLPI-Agent-$V-x64\.msi" } | Select-Object -First 1
if (-not $line) { throw "Empreinte du MSI introuvable dans $sumFile" }
$expected = ($line -split '\s+')[0]
$actual = (Get-FileHash $msi -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected.ToLower()) { throw "SHA-256 incorrect pour le MSI" }
Write-Host "SHA-256 OK : $actual"

Write-Host '### 3. Installation silencieuse (msiexec /quiet)'
$msiArgs = @(
    '/i', "`"$msi`"", '/quiet', '/norestart', '/l*v', 'C:\Windows\Temp\glpi-agent-msi.log',
    'SERVER=https://srv-gsi-01.schaffter.lan/',
    "TAG=$($cfg.tag)",
    'CA_CERT_FILE=C:\ProgramData\SchaffterPives\schaffter-lab-ca.crt',
    "USER=$($cfg.user)", "PASSWORD=$($cfg.password)",
    'EXECMODE=1',                    # 1 = service Windows
    'RUNNOW=1',                      # premier inventaire immédiat
    'ADD_FIREWALL_EXCEPTION=1',      # port 62354 (déclenchement depuis GLPI)
    'HTTPD_TRUST=127.0.0.1/32,10.10.10.20/32'
)
$p = Start-Process msiexec.exe -ArgumentList $msiArgs -Wait -PassThru
Write-Host "msiexec code retour : $($p.ExitCode)"
Get-Service glpi-agent | Format-Table Name, Status, StartType -AutoSize

Stop-Transcript
Write-Host ''
Write-Host 'Termine. Vous pouvez fermer cette fenetre.' -ForegroundColor Green
