#!/usr/bin/env bash
# Sauvegarde le trafic GitHub de JeKa dans data/. Relançable sans créer de doublons.
# Nécessite gh, jq, et GH_TOKEN (Administration: read sur le dépôt suivi).
set -euo pipefail
REPO="${TARGET_REPO:-jeka-dev/jeka}"
cd "$(dirname "$0")/.."
mkdir -p data
TODAY="$(date -u +%F)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

gh api "repos/$REPO/traffic/views" > "$TMP/views.json"
gh api "repos/$REPO/traffic/clones" > "$TMP/clones.json"
gh api "repos/$REPO/traffic/popular/referrers" > "$TMP/referrers.json"
gh api "repos/$REPO/traffic/popular/paths" > "$TMP/paths.json"
gh api "repos/$REPO" > "$TMP/repo.json"

# merge FICHIER ENTETE NB_COLONNES_CLE : les nouvelles lignes (stdin) remplacent les anciennes de même clé.
merge() {
  local file="$1" header="$2" keys="$3"
  cat > "$TMP/new"
  { if [ -f "$file" ]; then tail -n +2 "$file"; fi; cat "$TMP/new"; } |
    awk -F, -v n="$keys" '{k=$1; for(i=2;i<=n;i++) k=k FS $i; r[k]=$0} END{for(k in r) print r[k]}' |
    LC_ALL=C sort > "$TMP/body"
  { echo "$header"; cat "$TMP/body"; } > "$TMP/out"
  mv "$TMP/out" "$file"
}

# Le jour en cours est incomplet : on ne garde que les jours terminés.
jq -rn --arg today "$TODAY" --slurpfile v "$TMP/views.json" --slurpfile c "$TMP/clones.json" '
  ($v[0].views  | map({(.timestamp[:10]): .}) | add // {}) as $v |
  ($c[0].clones | map({(.timestamp[:10]): .}) | add // {}) as $c |
  (($v + $c) | keys[]) | select(. < $today) |
  [., ($v[.].count // 0), ($v[.].uniques // 0), ($c[.].count // 0), ($c[.].uniques // 0)] | join(",")
' | merge data/traffic.csv "date,views,unique_visitors,clones,unique_cloners" 1

# Attention : totaux glissants sur 14 jours, pas des chiffres du jour.
jq -r --arg d "$TODAY" '.[] | [$d, (.referrer | gsub(",";" ")), .count, .uniques] | join(",")' "$TMP/referrers.json" |
  merge data/referrers.csv "snapshot_date,referrer,views_14d,unique_visitors_14d" 2

# Les 10 pages les plus vues seulement (limite de GitHub), aussi en total glissant sur 14 jours.
jq -r --arg d "$TODAY" '.[] | [$d, (.path | gsub(",";"%2C")), .count, .uniques] | join(",")' "$TMP/paths.json" |
  merge data/pages.csv "snapshot_date,path,views_14d,unique_visitors_14d" 2

jq -r --arg d "$TODAY" '[$d, .stargazers_count, .forks_count] | join(",")' "$TMP/repo.json" |
  merge data/stars.csv "date,stars,forks" 1
