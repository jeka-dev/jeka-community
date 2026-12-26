#!/usr/bin/env python3
"""Met en forme la réponse de l'agent et ouvre l'issue de la semaine. Usage : weekly_issue.py REPONSE.json [--dry-run]

Le brouillon n'est inclus que si le dépôt est privé. Nécessite gh et GH_TOKEN (issues: write).
"""
import datetime as dt, json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "jeka-dev/jeka-community")
ASSIGNEE = os.environ.get("ASSIGNEE", "djeang")


def gh(*args, data=None):
    r = subprocess.run(["gh", "api", *args], input=data, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"::error::GitHub : {(r.stdout + r.stderr)[:500]}")
    return json.loads(r.stdout)


def no_mention(text):
    """Un @nom dans une issue prévient cette personne : on le neutralise."""
    return re.sub(r"@(?=[A-Za-z0-9])", "@\u200b", text)


answer = json.loads(pathlib.Path(sys.argv[1]).read_text())
result = answer.get("structured_output")
if answer.get("is_error") or not result:
    sys.exit(f"::error::L'agent n'a pas donné de proposition : {str(answer.get('result') or answer.get('subtype'))[:500]}")

private = gh(f"repos/{REPO}")["private"]
draft = result.get("draft", "").strip()
parts = [no_mention(result["body"].strip()), "## Qui parle de JeKa", no_mention(result["mentions"].strip()),
         "## Les chiffres", (ROOT / "context" / "metrics.md").read_text().strip()]
if draft and private:
    fence = "`" * max(4, 1 + max((len(m) for m in re.findall(r"`+", draft)), default=0))
    parts += ["## Brouillon à relire", f"{fence}text\n{draft}\n{fence}"]
elif draft:
    parts += ["## Brouillon", "Cette action est un post. Son brouillon n'est pas affiché, parce que ce dépôt est public. "
              "L'agent community-manager de jeka-dev/jeka peut en rédiger un."]
parts += ["---", "**Ta réponse sert à la semaine suivante :** ferme l'issue comme *completed* si c'est fait, comme *not planned* "
          "si tu refuses, et ajoute un commentaire pour dire pourquoi. Rien n'est publié sans toi."]
title = f"{dt.date.today():%d/%m} : {no_mention(' '.join(result['title'].split()))}"[:200]
body = "\n\n".join(parts)

if "--dry-run" in sys.argv:
    print(title, body, sep="\n\n")
else:
    issue = gh("-X", "POST", f"repos/{REPO}/issues", "--input", "-",
               data=json.dumps({"title": title, "body": body, "labels": ["proposition"], "assignees": [ASSIGNEE]}))
    print(issue["html_url"])
