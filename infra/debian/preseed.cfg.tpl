#### Preseed Debian 13 (trixie) - POC GLPI Schaffter Pives
# Gabarit : les valeurs __XXX__ sont remplacées par infra/build-debian-iso.py
# à partir de secrets/secrets.json (jamais versionné).
# Une seule ISO sert pour toutes les VM Debian : le nom et l'IP de chaque VM
# sont lus dans la config VMware (guestinfo.poc.*) par postinstall.sh.

### Langue, pays, clavier
d-i debian-installer/language string fr
d-i debian-installer/country string CH
d-i debian-installer/locale string fr_CH.UTF-8
d-i keyboard-configuration/xkb-keymap select ch(fr)

### Réseau (DHCP du NAT VMware pendant l'installation, IP fixe ensuite)
d-i netcfg/choose_interface select auto
d-i netcfg/get_hostname string debian
d-i netcfg/get_domain string schaffter.lan
d-i netcfg/wireless_wep string
d-i hw-detect/load_firmware boolean false

### Miroir
d-i mirror/country string manual
d-i mirror/http/hostname string deb.debian.org
d-i mirror/http/directory string /debian
d-i mirror/http/proxy string

### Comptes : pas de mot de passe root (root désactivé, admin via sudo)
d-i passwd/root-login boolean false
d-i passwd/user-fullname string Administrateur POC
d-i passwd/username string __ADMIN_USER__
d-i passwd/user-password-crypted password __ADMIN_PWHASH__

### Horloge
d-i clock-setup/utc boolean true
d-i time/zone string Europe/Zurich
d-i clock-setup/ntp boolean true

### Partitionnement : disque entier, une partition + swap
d-i partman-auto/disk string /dev/sda
d-i partman-auto/method string regular
d-i partman-auto/choose_recipe select atomic
d-i partman-lvm/device_remove_lvm boolean true
d-i partman-md/device_remove_md boolean true
d-i partman-efi/non_efi_system boolean true
d-i partman-partitioning/confirm_write_new_label boolean true
d-i partman/choose_partition select finish
d-i partman/confirm boolean true
d-i partman/confirm_nooverwrite boolean true

### APT
d-i apt-setup/non-free-firmware boolean true
d-i apt-setup/services-select multiselect security, updates
d-i apt-setup/cdrom/set-first boolean false
d-i apt-setup/disable-cdrom-entries boolean true

### Paquets : système de base sans interface graphique + SSH
tasksel tasksel/first multiselect standard, ssh-server
d-i pkgsel/include string open-vm-tools sudo curl wget ca-certificates gnupg vim unattended-upgrades apt-listchanges
d-i pkgsel/upgrade select full-upgrade
popularity-contest popularity-contest/participate boolean false

### Chargeur de démarrage
d-i grub-installer/only_debian boolean true
d-i grub-installer/with_other_os boolean true
d-i grub-installer/bootdev string /dev/sda

### Post-installation (nom, IP fixe, /etc/hosts, durcissement SSH)
d-i preseed/late_command string cp /cdrom/postinstall.sh /target/root/postinstall.sh; in-target sh /root/postinstall.sh

### Fin : extinction (le script hôte détecte la fin, éjecte l'ISO et fait le snapshot)
d-i finish-install/reboot_in_progress note
d-i debian-installer/exit/poweroff boolean true
