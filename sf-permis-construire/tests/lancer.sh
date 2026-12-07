#!/usr/bin/env bash
# Exécute la préparation, les 20 KPI et les vérifications sur le jeu de test.
# Usage : PGHOST=... PGPORT=... PGUSER=... PGDATABASE=... ./tests/lancer.sh
set -euo pipefail
cd "$(dirname "$0")/.."
psql -v ON_ERROR_STOP=1 -q -f tests/jeu_test.sql -f sql/01_vue_permis.sql
psql -v ON_ERROR_STOP=1 -q -f sql/02_kpi.sql > /dev/null
psql -v ON_ERROR_STOP=1 -q -f tests/verifications.sql
