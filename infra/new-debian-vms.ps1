<#
.SYNOPSIS
  Crée et installe automatiquement les VM Debian du POC GLPI (VMware Workstation).

.DESCRIPTION
  1. Construit l'ISO d'installation automatique (preseed) avec build-debian-iso.py.
  2. Pour chaque VM : disque (vmware-vdiskmanager), fichier .vmx (réseau NAT VMnet8
     10.10.10.0/24, nom et IP passés à l'invité via guestinfo.poc.*).
  3. Démarre les installations, attend l'extinction de fin d'installation,
     éjecte l'ISO, applique la RAM finale et prend le snapshot "01-installation-de-base".

.EXAMPLE
  .\new-debian-vms.ps1                       # toutes les VM
  .\new-debian-vms.ps1 -Only srv-gsi-01      # une seule
#>
param(
    [string[]]$Only,
    [string]$VmRoot = "$env:USERPROFILE\Documents\Virtual Machines\POC-GLPI",
    [string]$SourceIso = "$PSScriptRoot\..\iso\debian-13.7.0-amd64-netinst.iso",
    [string]$Python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
)
$ErrorActionPreference = 'Stop'
$ws      = "C:\Program Files (x86)\VMware\VMware Workstation"
$vmrun   = "$ws\vmrun.exe"
$vdisk   = "$ws\vmware-vdiskmanager.exe"
$secrets = Resolve-Path "$PSScriptRoot\..\secrets\secrets.json"

# Nom, IP, RAM finale (Mo), RAM pendant l'installation, vCPU, disque (Go)
$vms = @(
    @{ Name='srv-lin1-01';     Ip='10.10.10.11'; Ram=1024; InstallRam=1024; Cpu=1; Disk=12 }
    @{ Name='srv-gsi-01';      Ip='10.10.10.20'; Ram=3072; InstallRam=1024; Cpu=2; Disk=30 }
    @{ Name='deb-client-01';   Ip='10.10.10.31'; Ram=1024; InstallRam=1024; Cpu=1; Disk=12 }
    @{ Name='snmp-printer-01'; Ip='10.10.10.51'; Ram=512;  InstallRam=1024; Cpu=1; Disk=8  }
)
if ($Only) { $vms = $vms | Where-Object { $Only -contains $_.Name } }

# --- 1. ISO preseed
New-Item -ItemType Directory -Force "$VmRoot\_iso" | Out-Null
# Garde-fou : le hash du preseed doit correspondre au mot de passe (voir JOURNAL : BOM PowerShell).
# Le mot de passe est passé en argument et non par un pipe PowerShell, qui ajouterait un BOM et un CRLF.
$sj = Get-Content $secrets -Raw | ConvertFrom-Json
$salt = $sj.admin_password_hash.Split('$')[2]
$check = (& "C:\Program Files\Git\usr\bin\openssl.exe" passwd -6 -salt $salt $sj.admin_password).Trim()
if ($check -ne $sj.admin_password_hash) { throw "admin_password_hash ne correspond pas à admin_password (secrets.json)" }
$autoIso = "$VmRoot\_iso\debian-13-poc-auto.iso"
& $Python -I "$PSScriptRoot\build-debian-iso.py" (Resolve-Path $SourceIso) $autoIso $secrets
if ($LASTEXITCODE) { throw "Échec construction ISO" }

function Set-VmxValue($vmx, $key, $value) {
    $lines = Get-Content $vmx | Where-Object { $_ -notmatch "^$([regex]::Escape($key))\s*=" }
    $lines + "$key = `"$value`"" | Set-Content -Encoding UTF8 $vmx
}

# --- 2. Création des VM
foreach ($vm in $vms) {
    $dir = Join-Path $VmRoot $vm.Name
    $vmx = Join-Path $dir "$($vm.Name).vmx"
    if (Test-Path $vmx) { Write-Warning "$($vm.Name) existe déjà, ignorée"; $vm.Skip = $true; continue }
    New-Item -ItemType Directory -Force $dir | Out-Null
    & $vdisk -c -s "$($vm.Disk)GB" -a lsilogic -t 0 (Join-Path $dir "$($vm.Name).vmdk") | Out-Null
    if ($LASTEXITCODE) { throw "Échec création disque $($vm.Name)" }
    @"
.encoding = "UTF-8"
config.version = "8"
virtualHW.version = "21"
displayName = "$($vm.Name)"
guestOS = "debian12-64"
firmware = "bios"
memsize = "$($vm.InstallRam)"
numvcpus = "$($vm.Cpu)"
cpuid.coresPerSocket = "1"
nvram = "$($vm.Name).nvram"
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
scsi0.present = "TRUE"
scsi0.virtualDev = "pvscsi"
scsi0:0.present = "TRUE"
scsi0:0.fileName = "$($vm.Name).vmdk"
sata0.present = "TRUE"
sata0:1.present = "TRUE"
sata0:1.deviceType = "cdrom-image"
sata0:1.fileName = "$autoIso"
sata0:1.startConnected = "TRUE"
ethernet0.present = "TRUE"
ethernet0.connectionType = "nat"
ethernet0.virtualDev = "vmxnet3"
ethernet0.addressType = "generated"
ethernet0.startConnected = "TRUE"
usb.present = "FALSE"
sound.present = "FALSE"
floppy0.present = "FALSE"
bios.bootOrder = "hdd,cdrom"
tools.syncTime = "TRUE"
guestinfo.poc.hostname = "$($vm.Name)"
guestinfo.poc.ip = "$($vm.Ip)"
"@ | Set-Content -Encoding UTF8 $vmx
    $vm.Vmx = $vmx
    & $vmrun -T ws start $vmx nogui
    Write-Host "Installation lancée : $($vm.Name)"
}

# --- 3. Attente de fin d'installation (la VM s'éteint), puis finalisation
$pending = @($vms | Where-Object { -not $_.Skip })
$deadline = (Get-Date).AddMinutes(60)
while ($pending.Count -and (Get-Date) -lt $deadline) {
    Start-Sleep 30
    $running = & $vmrun -T ws list
    foreach ($vm in @($pending)) {
        if ($running -notcontains $vm.Vmx) {
            Set-VmxValue $vm.Vmx 'sata0:1.startConnected' 'FALSE'
            Set-VmxValue $vm.Vmx 'sata0:1.fileName' ''
            Set-VmxValue $vm.Vmx 'memsize' $vm.Ram
            & $vmrun -T ws snapshot $vm.Vmx '01-installation-de-base'
            & $vmrun -T ws start $vm.Vmx nogui
            Write-Host "$($vm.Name) installée, snapshot 01-installation-de-base, redémarrée ($(Get-Date -f HH:mm))"
            $pending = @($pending | Where-Object { $_.Name -ne $vm.Name })
        }
    }
}
if ($pending.Count) { Write-Warning "Délai dépassé pour : $($pending.Name -join ', ')" }
