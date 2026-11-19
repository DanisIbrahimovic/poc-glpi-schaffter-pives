# Conclusion

Le POC démontre que **GLPI 12.0.2** répond aux besoins de Schaffter Pives :

- **Installation sécurisée** sur Debian 13 : HTTPS avec la CA de l'entreprise, données hors du dossier web, comptes par défaut neutralisés, pare-feu, SSH durci, aucune alerte de sécurité dans GLPI ; sauvegarde initiale puis sauvegarde nocturne avec test de restauration réussi.
- **Annuaire** : SRV-LIN1-01 a été recréé avec OpenLDAP (StartTLS obligatoire, compte de service en lecture seule) et ajouté à GLPI depuis l'interface web ; utilisateurs et groupes importés et synchronisés chaque nuit.
- **Organisation par département** : 13 entités conformes à l'organigramme, droits attribués automatiquement d'après les groupes LDAP (un responsable voit tout son département, un employé seulement ses tickets) ; 20 lieux sur les 3 sites.
- **Inventaire** : CI saisis à la main avec numérotation automatique, informations techniques, administratives et financières, contrats ; agents Linux et Windows déployés comme en production (paquet, MSI silencieux) et rangés par tag ; découverte et inventaire SNMP d'une imprimante (compteurs, consommables) et import des équipements découverts.
- **Helpdesk** : catalogue de services, catégories visibles selon le département, champs obligatoires, SLA sur calendrier ouvré avec jours fériés vaudois, escalade, règles d'attribution, validation des demandes d'accès par le responsable, fermeture automatique à 48 h. Le scénario de l'évaluation et 9 tests complémentaires sont réussis.

**Adaptations par rapport au contexte réel** : l'annuaire LIN1 a été recréé ; l'imprimante est simulée (enregistrement SNMP d'une vraie Brother HL-5370DW) faute de matériel ; les notifications e-mail ne sont pas envoyées (pas de serveur mail) ; les comptes de démonstration partagent un mot de passe commun pour la démonstration.

**Difficultés principales** : les nouveautés de GLPI 12 (catalogue de services, ré-authentification, profils par défaut), la logique des règles (groupe demandeur nécessaire à la validation, ordre des règles d'import) et plusieurs pièges d'environnement (PowerShell 5.1, réseau VMware). Le journal de bord les documente avec leur solution.

**Suite recommandée** : SNMPv3, relais mail pour les notifications, déploiement de l'agent par GPO, inventaire des écrans et téléphones, tableaux de bord par département, 2FA pour les comptes locaux, sauvegardes externalisées.
