# Premier démarrage de win-client-01 (lancé par FirstLogonCommands de autounattend.xml)
# IP fixe, /etc/hosts équivalent, ping autorisé, nettoyage des traces de mot de passe, extinction.
$ErrorActionPreference = 'Continue'
Start-Transcript -Path C:\Windows\Temp\setup-win.log

$ip = '10.10.10.41'; $gw = '10.10.10.2'; $dns = '10.10.10.2'
$nic = Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | Select-Object -First 1
if (-not $nic) { $nic = Get-NetAdapter -Physical | Select-Object -First 1 }
Set-NetIPInterface -InterfaceIndex $nic.ifIndex -Dhcp Disabled
Get-NetIPAddress -InterfaceIndex $nic.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false
Remove-NetRoute -InterfaceIndex $nic.ifIndex -DestinationPrefix 0.0.0.0/0 -Confirm:$false -ErrorAction SilentlyContinue
New-NetIPAddress -InterfaceIndex $nic.ifIndex -IPAddress $ip -PrefixLength 24 -DefaultGateway $gw
Set-DnsClientServerAddress -InterfaceIndex $nic.ifIndex -ServerAddresses $dns
Set-DnsClient -InterfaceIndex $nic.ifIndex -ConnectionSpecificSuffix 'schaffter.lan'
Set-DnsClientGlobalSetting -SuffixSearchList @('schaffter.lan')
Set-NetConnectionProfile -InterfaceIndex $nic.ifIndex -NetworkCategory Private -ErrorAction SilentlyContinue

$hosts = @"

# POC GLPI Schaffter Pives
10.10.10.11 srv-lin1-01.schaffter.lan srv-lin1-01
10.10.10.20 srv-gsi-01.schaffter.lan srv-gsi-01
10.10.10.31 deb-client-01.schaffter.lan deb-client-01
10.10.10.41 win-client-01.schaffter.lan win-client-01
10.10.10.51 snmp-printer-01.schaffter.lan snmp-printer-01
"@
Add-Content -Path "$env:windir\System32\drivers\etc\hosts" -Value $hosts -Encoding ASCII

# Ping entrant (tests réseau, découverte GLPI)
Enable-NetFirewallRule -Name 'FPS-ICMP4-ERQ-In' -ErrorAction SilentlyContinue

# Sécurité : supprimer les copies de l'unattend (mot de passe en clair) et l'autologon
Remove-Item C:\Windows\Panther\unattend.xml, C:\Windows\Panther\Unattend\unattend.xml -Force -ErrorAction SilentlyContinue
$wl = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
Set-ItemProperty $wl -Name AutoAdminLogon -Value '0'
Remove-ItemProperty $wl -Name DefaultPassword -ErrorAction SilentlyContinue

Stop-Transcript
# Extinction : le script hôte détecte la fin, éjecte les ISO et prend le snapshot
shutdown /s /t 10 /c "POC GLPI : configuration terminée"
