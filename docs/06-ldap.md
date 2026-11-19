# Déroulement de la connexion du LDAP et habilitations

## Extension LDAP de PHP

Installée avec la pile (`php8.4-ldap`, chapitre 4) ; `php -m | grep ldap` → `ldap` ; *Configuration > Générale > Système* (et `bin/console system:check_requirements`) : « ldap extension – OK ».

## Ajout de l'annuaire dans l'interface web de SRV-GSI-01

*Configuration > Authentification > Annuaires LDAP > Ajouter* (GLPI demande de ressaisir son mot de passe).

![Configuration > Authentification](images/ldap-01-config-authentification.png)

| Champ | Valeur |
|---|---|
| Nom | `SRV-LIN1-01 - OpenLDAP Schaffter Pives` |
| Serveur par défaut / Activé | Oui / Oui |
| Serveur / Port | `srv-lin1-01.schaffter.lan` / `389` |
| Filtre de connexion | `(objectClass=inetOrgPerson)` |
| BaseDN | `dc=schaffter,dc=lan` |
| Utiliser bind | Oui |
| DN du compte | `cn=glpi-bind,ou=services,dc=schaffter,dc=lan` (+ son mot de passe) |
| Champ de l'identifiant | `uid` |
| Champ de synchronisation | `entryuuid` |

![Formulaire d'ajout](images/ldap-03-formulaire-ajout.png)

Juste après l'ajout, le test **échoue** : c'est attendu, car le serveur refuse tout bind sans chiffrement.

![Premier test échoué](images/ldap-04-apres-ajout.png)

**Onglet *Informations avancées*** → *Utiliser TLS* = **Oui** (StartTLS sur le port 389 ; GLPI fait confiance à la CA du labo installée dans le magasin système de SRV-GSI-01).

![StartTLS](images/ldap-05-starttls.png)

**Onglet *Utilisateurs*** : correspondance des champs – nom `sn`, prénom `givenname`, e-mail `mail`, téléphone `telephonenumber`, titre `title`, commentaires `departmentnumber`.

![Champs utilisateurs](images/ldap-06-champs-utilisateurs.png)

**Onglet *Groupes*** : type de recherche « Dans les utilisateurs », attribut `memberof`, filtre des groupes `(objectClass=groupOfNames)`, attribut membre `member`, utiliser le DN = Oui.

![Groupes via memberOf](images/ldap-07-groupes-memberof.png)

**Onglet *Tester*** : flux TCP, Base DN, URI, connexion bind et recherche réussis (24 entrées).

![Test réussi](images/ldap-08-test-reussi.png)

## Import des groupes puis des utilisateurs

Les groupes sont importés **avant** les utilisateurs pour que chaque utilisateur soit rattaché à ses groupes dès l'import.

1. *Administration > Groupes > Liaison annuaire LDAP > Importation de nouveaux groupes > Rechercher* → 14 groupes trouvés via `memberOf` → tout cocher → *Actions > Importer*.

![Groupes trouvés](images/ldap-10-groupes-trouves.png)

2. *Administration > Utilisateurs > Liaison annuaire LDAP > Importation de nouveaux utilisateurs > Rechercher* → tout cocher → *Actions > Importer* (la liste est paginée par 15 : deux passages).

![Import des utilisateurs](images/ldap-14-utilisateurs-import-c-resultat.png)

Résultat : 24 utilisateurs et 14 groupes, appartenances identiques à l'annuaire.

![Utilisateurs importés](images/ldap-15-liste-utilisateurs.png)

## Test de connexion avec un compte LDAP

Page de connexion → *Source de connexion* : « SRV-LIN1-01 - OpenLDAP Schaffter Pives » → `julien.favre` : connexion réussie.

![Connexion LDAP](images/ldap-17-login-page-julien.favre.png)

## Synchronisation automatique

`/etc/cron.d/glpi-ldapsync` : `15 2 * * * www-data php bin/console ldap:synchronize_users` (chaque nuit ; journal `/var/log/glpi/ldapsync.log`). Premier passage : 24 utilisateurs synchronisés. La synchronisation rejoue aussi les règles d'habilitation. À la main : *Administration > Utilisateurs > Liaison annuaire LDAP > Synchronisation des utilisateurs déjà importés*.

## Habilitations : qui voit quoi

Exigence : un chef de département voit tous les actifs de son département. Mis en place par des **règles d'affectation d'habilitations** basées sur les groupes LDAP : *Administration > Règles > Règles d'affectation d'habilitations à un utilisateur*.

| Règle | Critère | Profil | Entité | Récursif |
|---|---|---|---|---|
| Responsable informatique | identifiant = `resp.info` | Super-Admin (par défaut) | Schaffter Pives | oui |
| Techniciens | groupe = `g-techniciens` | Technician (par défaut) | Schaffter Pives | oui |
| Direction générale | groupe = `g-direction` | Observer | Schaffter Pives | oui |
| Employés *département* (×12) | groupe = `g-<département>` | Self-Service + groupe par défaut | entité du département | non |
| Responsable *département* (×12) | groupe = `g-<département>` **et** `g-directeurs` | Observer (par défaut) | entité du département | oui |

La règle par défaut « Root » (Self-Service à la racine pour tout utilisateur LDAP) est **désactivée**, sinon chacun verrait toute l'entreprise.

![Règles d'habilitation](images/habilitations-01-regles.png)
![Règle Responsable Marketing](images/habilitations-02-regle-responsable-marketing.png)

Exemples obtenus : `julien.favre` → Self-Service@Marketing ; `claire.dubois` → Self-Service@Marketing + Observer@Marketing (récursif) ; `kevin.morel` → Technician@Schaffter Pives (récursif) ; `laurent.schaffter` (PDG) → Observer sur toute l'entreprise.

**Test** : la directrice Marketing ne voit que le Mac du Marketing dans *Parc > Ordinateurs*.

![Visibilité directrice Marketing](images/habilitations-04-claire-dubois-ordinateurs.png)
