#!/usr/bin/env bash
# Tests T6 (fermeture automatique après 48 h sans réponse) et T7 (escalade à 75 % du TTR), sur srv-gsi-01 (root).
# Pour ne pas attendre 48 h / plusieurs heures, on recule les dates en base puis on lance l'action automatique,
# exactement comme le ferait le cron GLPI. Usage : 13_tests_helpdesk_serveur.sh <id_ticket_resolu> <id_ticket_escalade>
set -euo pipefail
T6="$1"; T7="$2"
CRON="sudo -u www-data php /var/www/glpi/front/cron.php"
q() { mariadb glpi -e "$1"; }

echo "### T6 - ticket $T6 résolu, demandeur sans réponse"
q "SELECT id, status, solvedate FROM glpi_tickets WHERE id=$T6"
q "UPDATE glpi_tickets SET solvedate = NOW() - INTERVAL 3 DAY, date_mod = NOW() - INTERVAL 3 DAY WHERE id=$T6"
q "UPDATE glpi_crontasks SET lastrun = NULL WHERE name='closeticket'"
$CRON closeticket >/dev/null 2>&1 || true
q "SELECT id, status AS statut_6_clos, solvedate, closedate FROM glpi_tickets WHERE id=$T6"
q "SELECT c.name, l.content FROM glpi_crontasklogs l JOIN glpi_crontasks c ON c.id=l.crontasks_id WHERE c.name='closeticket' ORDER BY l.id DESC LIMIT 2"

echo "### T7 - escalade SLA du ticket $T7 (niveau prévu à 75 % du TTR)"
q "SELECT st.tickets_id, sl.name niveau, st.date FROM glpi_slalevels_tickets st JOIN glpi_slalevels sl ON sl.id=st.slalevels_id WHERE st.tickets_id=$T7"
q "UPDATE glpi_slalevels_tickets SET date = NOW() - INTERVAL 1 MINUTE WHERE tickets_id=$T7"
q "UPDATE glpi_crontasks SET lastrun = NULL WHERE name='slaticket'"
$CRON slaticket >/dev/null 2>&1 || true
q "SELECT g.name groupe_attribue FROM glpi_groups_tickets gt JOIN glpi_groups g ON g.id=gt.groups_id WHERE gt.tickets_id=$T7 AND gt.type=2"
