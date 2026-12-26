# Fonctions communes aux scripts de sauvegarde. Attend $TMP, un dossier temporaire.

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
