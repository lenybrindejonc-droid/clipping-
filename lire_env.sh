# Lit le fichier .env SANS l'exécuter comme des commandes.
# Avant, une clé contenant < > $ & ; ou des espaces cassait le lancement
# (« ./.env: line 11: your_api_key: No such file or directory »).
lire_env() {
  local f="${1:-.env}" ligne cle val n=0
  [ -f "$f" ] || return 0
  while IFS= read -r ligne || [ -n "$ligne" ]; do
    n=$((n + 1))
    ligne="${ligne%$'\r'}"
    [[ "$ligne" =~ ^[[:space:]]*(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]] || continue
    cle="${BASH_REMATCH[2]}"
    val="${BASH_REMATCH[3]}"
    if [[ "$val" =~ ^\"(.*)\"[[:space:]]*$ || "$val" =~ ^\'(.*)\'[[:space:]]*$ ]]; then
      val="${BASH_REMATCH[1]}"
    fi
    if [[ "$val" == *"<"* || "$val" == *">"* ]]; then
      echo "⚠️  .env ligne $n ($cle) contient < ou > : c'est sûrement un exemple à remplacer"
      echo "    par ta vraie clé (sans les < >). Corrige avec : nano $f"
    fi
    export "$cle=$val"
  done < "$f"
}
