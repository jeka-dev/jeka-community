#!/usr/bin/env bash
# Sauvegarde les visites de jeka.dev et de la doc (GoatCounter) dans data/. Relançable sans créer de doublons.
# Nécessite curl, jq, GNU date, et GOATCOUNTER_TOKEN (lecture des statistiques).
set -euo pipefail
BASE="${GOATCOUNTER_URL:-https://jeka.goatcounter.com}/api/v0"
cd "$(dirname "$0")/.."
mkdir -p data
TODAY="$(date -u +%F)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
. scripts/lib.sh

# get CHEMIN PARAMETRES... : 4 requêtes par seconde au maximum.
get() {
  local path="$1"; shift
  sleep 0.4
  local args=(); for p in "$@"; do args+=(--data-urlencode "$p"); done
  if ! curl -sS --fail-with-body --retry 3 --max-time 30 -G "$BASE/$path" "${args[@]}" \
    -H 'Content-Type: application/json' -H "Authorization: Bearer $GOATCOUNTER_TOKEN" > "$TMP/response"; then
    echo "::error::GoatCounter a refusé $path ($*) : $(head -c 300 "$TMP/response" | tr '\r\n' '  ')" >&2
    return 1
  fi
  cat "$TMP/response"
}

# Le premier jour demandé peut être tronqué (fuseau horaire du compte) et le jour en cours est incomplet : on les écarte.
FIRST="$(date -u -d "$TODAY -15 days" +%F)"
get stats/hits "start=${FIRST}T00:00:00Z" group=day limit=100 > "$TMP/hits.json"
if [ "$(jq -r '.more // false' "$TMP/hits.json")" = true ]; then
  echo "::warning::Plus de 100 pages vues : seules les 100 premières sont sauvegardées."
fi
jq -r --arg first "$FIRST" --arg today "$TODAY" '
  .hits[]? | select(.event | not) | (.path | gsub(",";"%2C") | gsub("[\r\n]";" ")) as $p |
  .stats[]? | .day[:10] as $d | select($d > $first and $d < $today and (.daily // 0) > 0) |
  [$d, $p, .daily] | join(",")
' "$TMP/hits.json" | merge data/site-pages.csv "date,path,visitors" 2

for i in 7 6 5 4 3 2 1; do
  d="$(date -u -d "$TODAY -$i days" +%F)"
  get stats/toprefs "start=${d}T00:00:00Z" "end=${d}T23:59:59Z" limit=100 > "$TMP/refs-$i.json"
  jq -r --arg d "$d" '.stats[]? | select(.count > 0) |
    [$d, (if (.name // "") == "" then "(direct)" else .name end | gsub(",";"%2C") | gsub("[\r\n]";" ")), .count] | join(",")
  ' "$TMP/refs-$i.json"
done > "$TMP/refs.csv"
merge data/site-referrers.csv "date,referrer,visitors" 2 < "$TMP/refs.csv"
