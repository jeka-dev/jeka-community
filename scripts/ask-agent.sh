#!/usr/bin/env bash
# Lance l'agent growth-lead et écrit sa réponse JSON sur la sortie standard. Dépense plafonnée à 2 dollars.
set -euo pipefail
cd "$(dirname "$0")/.."
# --restricted ignore les fichiers .claude/ du dépôt : on passe la définition de l'agent explicitement.
AGENTS="$(python3 - .claude/agents/growth-lead.md <<'PY'
import json, re, sys
head, body = re.match(r"---\n(.*?)\n---\n(.*)", open(sys.argv[1]).read(), re.S).groups()
meta = dict(line.split(": ", 1) for line in head.splitlines())
print(json.dumps({meta["name"]: {"description": meta["description"], "prompt": body.strip(),
                                 # Sans StructuredOutput, l'agent ne peut pas rendre sa réponse au format demandé
                                 "tools": meta["tools"].split(", ") + ["StructuredOutput"]}}))
PY
)"
TOOLS="Read,Grep,Glob,WebSearch,WebFetch"
"${CLAUDE:-claude}" -p "Nous sommes le $(date -u +%F). Prépare la proposition de la semaine." \
  --agents "$AGENTS" --agent growth-lead --model sonnet \
  --tools "$TOOLS" --allowedTools "Grep,Glob,WebSearch,WebFetch,StructuredOutput" --permission-mode dontAsk \
  --restricted --strict-mcp-config --max-budget-usd 2 --no-session-persistence \
  --output-format json --json-schema "$(cat scripts/proposal.schema.json)" < /dev/null
