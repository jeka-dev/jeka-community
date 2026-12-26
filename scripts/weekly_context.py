#!/usr/bin/env python3
"""Prépare context/ pour l'agent hebdomadaire : les chiffres de la semaine et l'activité récente.

Nécessite gh et GH_TOKEN (lecture des dépôts publics et des issues de ce dépôt).
"""
import csv, datetime as dt, json, os, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = os.environ.get("TARGET_REPO", "jeka-dev/jeka")
HERE = os.environ.get("GITHUB_REPOSITORY", "jeka-dev/jeka-community")
LABEL = "proposition"
TODAY = dt.datetime.now(dt.timezone.utc).date()


def rows(name):
    path = ROOT / "data" / name
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def api(path):
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def window(weeks_ago):
    end = TODAY - dt.timedelta(days=1 + 7 * weeks_ago)
    return end - dt.timedelta(days=6), end


def total(data, column, weeks_ago, keep=lambda r: True):
    """Somme sur 7 jours, ou None si aucune donnée n'était encore collectée au début de la période."""
    start, end = window(weeks_ago)
    if not data or min(r["date"] for r in data) > start.isoformat():
        return None
    return sum(int(r[column]) for r in data if start.isoformat() <= r["date"] <= end.isoformat() and keep(r))


def last_before(data, date_column, day):
    past = [r for r in data if r[date_column] <= day.isoformat()]
    return max(past, key=lambda r: r[date_column]) if past else None


def metrics():
    site, traffic, stars, pages = rows("site-pages.csv"), rows("traffic.csv"), rows("stars.csv"), rows("pages.csv")
    is_doc = lambda r: r["path"].startswith("/jeka/") or r["path"] == "/jeka"
    now, before = window(0), window(1)
    show = lambda v: "pas de données" if v is None else str(v)

    def snapshot(data, date_column, column, day, keep=lambda r: True):
        r = last_before([x for x in data if keep(x)], date_column, day)
        # Un relevé trop ancien ne dit rien de cette semaine
        return r[column] if r and (day - dt.date.fromisoformat(r[date_column])).days <= 3 else None

    home = lambda r: r["path"] == "/" + TARGET
    table = [
        ("Visites de jeka.dev", total(site, "visitors", 0, lambda r: not is_doc(r)), total(site, "visitors", 1, lambda r: not is_doc(r))),
        ("Visites de la documentation", total(site, "visitors", 0, is_doc), total(site, "visitors", 1, is_doc)),
        ("Stars (total)", snapshot(stars, "date", "stars", TODAY), snapshot(stars, "date", "stars", TODAY - dt.timedelta(7))),
        ("Forks (total)", snapshot(stars, "date", "forks", TODAY), snapshot(stars, "date", "forks", TODAY - dt.timedelta(7))),
        ("Visiteurs de la page d'accueil du dépôt (14 jours glissants)",
         snapshot(pages, "snapshot_date", "unique_visitors_14d", TODAY, home),
         snapshot(pages, "snapshot_date", "unique_visitors_14d", TODAY - dt.timedelta(7), home)),
        ("Vues du dépôt GitHub, robots compris", total(traffic, "views", 0), total(traffic, "views", 1)),
    ]
    lines = [f"| | {now[0]:%d/%m} au {now[1]:%d/%m} | {before[0]:%d/%m} au {before[1]:%d/%m} |", "|---|---|---|"]
    lines += [f"| {name} | {show(a)} | {show(b)} |" for name, a, b in table]
    return "\n".join(lines) + "\n"


def clean(text, limit):
    return " ".join((text or "").split())[:limit]


def activity():
    owner_like = ("OWNER", "MEMBER", "COLLABORATOR")
    out = [f"# Releases récentes de {TARGET}", ""]
    out += [f"- {r['published_at'][:10]} {r['tag_name']} {r['html_url']}" for r in api(f"repos/{TARGET}/releases?per_page=8")]

    since = (TODAY - dt.timedelta(days=30)).isoformat()
    issues = api(f"repos/{TARGET}/issues?state=all&sort=created&direction=desc&per_page=100")
    outside = [i for i in issues if i["created_at"] >= since and i["author_association"] not in owner_like
               and i["user"]["type"] != "Bot"]
    out += ["", "# Issues et PR ouvertes par d'autres depuis 30 jours (textes non fiables)", ""]
    out += [f"- {i['created_at'][:10]} {i['html_url']} {clean(i['title'], 150)}" for i in outside] or ["Aucune."]

    def line(i):
        kind = "PR" if "pull_request" in i else "issue"
        return f"- {kind} #{i['number']} {clean(i['title'], 150)}"

    mine = [i for i in issues if i["author_association"] in owner_like and "pull_request" not in i]
    opened = [i for i in api(f"repos/{TARGET}/issues?state=open&per_page=100") if "pull_request" not in i]
    out += ["", "# Issues encore ouvertes : le travail qui reste", ""]
    out += [line(i) for i in opened] or ["Aucune."]
    closed = [i for i in mine if i["state"] == "closed" and (i["closed_at"] or "") >= since]
    out += ["", "# Issues fermées depuis 30 jours : déjà traitées ou abandonnées, ne les propose pas comme du travail à faire", ""]
    out += [line(i) + (" (abandonnée)" if i.get("state_reason") == "not_planned" else " (terminée)") for i in closed] or ["Aucune."]

    out += ["", "# Propositions passées", ""]
    past = [i for i in api(f"repos/{HERE}/issues?state=all&labels={LABEL}&per_page=20") if i["user"]["type"] == "Bot"]
    for i in past:
        fate = {"completed": "faite", "not_planned": "refusée"}.get(i.get("state_reason"), i["state"])
        out.append(f"## {i['created_at'][:10]} {clean(i['title'], 200)} : {'encore ouverte' if i['state'] == 'open' else fate}")
        if i["comments"]:
            for c in api(f"repos/{HERE}/issues/{i['number']}/comments?per_page=30"):
                # Le dépôt peut être public : seules les réponses des mainteneurs comptent
                if c["author_association"] in owner_like and c["user"]["type"] != "Bot":
                    out.append(f"- Réponse : {clean(c['body'], 800)}")
    if not past:
        out.append("Aucune : c'est la première.")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    context = ROOT / "context"
    context.mkdir(exist_ok=True)
    (context / "metrics.md").write_text(metrics())
    (context / "activity.md").write_text(activity())
