<#
.SYNOPSIS
  Crée et installe automatiquement win-client-01 (Windows 11 Pro) pour le POC GLPI.

.DESCRIPTION
  1. Génère autounattend.xml (depuis le gabarit + secrets) et une petite ISO avec
     autounattend.xml + setup-win.ps1.
  2. Crée la VM (BIOS, NVMe 64 Go, e1000e sur VMnet8 NAT, 4 Go / 2 vCPU).
  3. Démarre l'installation, attend l'extinction faite par setup-win.ps1,
     éjecte les ISO et prend le snapshot "01-installation-de-base".
#>
param(
    [string]$Name = 'win-client-01',
    [int]$RamMB = 4096,
    [int]$Cpu = 2,
    [int]$DiskGB = 64,
    [string]$VmRoot = "$env:USERPROFILE\Documents\Virtual Machines\POC-GLPI",
    [string]$WinIso = "$PSScriptRoot\..\iso\Win11_23H2_French_x64v2.iso",
    [string]$Python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
)
$ErrorActionPreference = 'Stop'
$ws    = "C:\Program Files (x86)\VMware\VMware Workstation"
$vmrun = "$ws\vmrun.exe"
$vdisk = "$ws\vmware-vdiskmanager.exe"
$s     = Get-Content "$PSScriptRoot\..\secrets\secrets.json" -Raw | ConvertFrom-Json
$dir   = Join-Path $VmRoot $Name
$vmx   = Join-Path $dir "$Name.vmx"
if (Test-Path $vmx) { throw "$Name existe déjà" }
New-Item -ItemType Directory -Force $dir, "$VmRoot\_iso" | Out-Null

# --- 1. autounattend + ISO
$esc = [Security.SecurityElement]::Escape($s.admin_password)
$xml = (Get-Content "$PSScriptRoot\windows\autounattend.xml.tpl" -Raw -Encoding UTF8).
    Replace('__ADMIN_USER__', $s.admin_user).Replace('__ADMIN_PASSWORD__', $esc)
$tmp = Join-Path $dir '_unattend'
New-Item -ItemType Directory -Force $tmp | Out-Null
[IO.File]::WriteAllText("$tmp\autounattend.xml", $xml, (New-Object Text.UTF8Encoding $false))
$ps1 = Get-Content "$PSScriptRoot\windows\setup-win.ps1" -Raw -Encoding UTF8
[IO.File]::WriteAllText("$tmp\setup-win.ps1", $ps1, (New-Object Text.UTF8Encoding $true))
$unIso = "$VmRoot\_iso\$Name-unattend.iso"
& $Python -I "$PSScriptRoot\build-unattend-iso.py" "$tmp\autounattend.xml" "$tmp\setup-win.ps1" $unIso
if ($LASTEXITCODE) { throw "Échec ISO unattend" }
Remove-Item -Recurse -Force $tmp   # pas de mot de passe en clair qui traîne

# --- 2. VM
& $vdisk -c -s "${DiskGB}GB" -a lsilogic -t 0 (Join-Path $dir "$Name.vmdk") | Out-Null
$winIsoFull = (Resolve-Path $WinIso).Path
@"
.encoding = "UTF-8"
config.version = "8"
virtualHW.version = "21"
displayName = "$Name"
guestOS = "windows11-64"
firmware = "bios"
memsize = "$RamMB"
numvcpus = "$Cpu"
cpuid.coresPerSocket = "$Cpu"
nvram = "$Name.nvram"
pciBridge0.present = "TRUE"
pciBridge4.present = "TRUE"
pciBridge4.virtualDev = "pcieRootPort"
pciBridge4.functions = "8"
pciBridge5.present = "TRUE"
pciBridge5.virtualDev = "pcieRootPort"
pciBridge5.functions = "8"
pciBridge6.present = "TRUE"
pciBridge6.virtualDev = "pcieRootPort"
pciBridge6.functions = "8"
pciBridge7.present = "TRUE"
pciBridge7.virtualDev = "pcieRootPort"
pciBridge7.functions = "8"
vmci0.present = "TRUE"
hpet0.present = "TRUE"
nvme0.present = "TRUE"
nvme0:0.present = "TRUE"
nvme0:0.fileName = "$Name.vmdk"
sata0.present = "TRUE"
sata0:0.present = "TRUE"
sata0:0.deviceType = "cdrom-image"
sata0:0.fileName = "$winIsoFull"
sata0:0.startConnected = "TRUE"
sata0:1.present = "TRUE"
sata0:1.deviceType = "cdrom-image"
sata0:1.fileName = "$unIso"
sata0:1.startConnected = "TRUE"
ethernet0.present = "TRUE"
ethernet0.connectionType = "nat"
ethernet0.virtualDev = "e1000e"
ethernet0.addressType = "generated"
ethernet0.startConnected = "TRUE"
usb.present = "TRUE"
ehci.present = "TRUE"
usb_xhci.present = "TRUE"
sound.present = "FALSE"
floppy0.present = "FALSE"
svga.graphicsMemoryKB = "262144"
bios.bootOrder = "hdd,cdrom"
tools.syncTime = "TRUE"
"@ | Set-Content -Encoding UTF8 $vmx
& $vmrun -T ws start $vmx
Write-Host "Installation Windows lancée ($(Get-Date -f HH:mm))"

# --- 3. Attente de l'extinction finale (setup-win.ps1)
$deadline = (Get-Date).AddMinutes(90)
do { Start-Sleep 30 } while (((& $vmrun -T ws list) -contains $vmx) -and (Get-Date) -lt $deadline)
if ((& $vmrun -T ws list) -contains $vmx) { throw "Délai dépassé pour $Name" }

$lines = Get-Content $vmx | Where-Object { $_ -notmatch '^sata0:[01]\.(fileName|startConnected)\s*=' }
$lines + 'sata0:0.fileName = ""' + 'sata0:0.startConnected = "FALSE"' +
         'sata0:1.fileName = ""' + 'sata0:1.startConnected = "FALSE"' | Set-Content -Encoding UTF8 $vmx
Remove-Item $unIso -Force   # contient le mot de passe en clair
& $vmrun -T ws snapshot $vmx '01-installation-de-base'
& $vmrun -T ws start $vmx
Write-Host "$Name installée, snapshot 01-installation-de-base, redémarrée ($(Get-Date -f HH:mm))"
