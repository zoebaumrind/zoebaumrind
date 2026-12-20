"""Rebuild the "Things I've built" table in README.md from Zoe's public GitHub repos.

Each row uses the repo's About box: its description, and its website (or its
GitHub Pages site if no website is set). Edit those on GitHub and the README
follows on the next run.
"""
import json
import os
import re
import sys
import urllib.request

USER = "zoebaumrind"
# Repos never listed: the profile repo itself, and the portfolio (linked at the top).
SKIP = {USER.lower(), "portfolio"}
# Display names for repos whose name doesn't read well on its own. New repos are
# named automatically from the repo name (e.g. my-new-thing -> My New Thing).
TITLES = {
    "i-saw-the-clips": "I Saw the Clips.",
    "no-context": "no context!",
    "somewhere-in-2027": "Somewhere in 2027",
    "unfinished-internet": "The Unfinished Internet",
}
# Fallback site links for repos whose About box has no website yet.
WEBSITES = {"no-context": "https://no-context-game.netlify.app/"}
# Link text for the site link (default "Visit").
LINK_LABELS = {"no-context": "Play it", "somewhere-in-2027": "Explore it", "i-saw-the-clips": "Read it"}
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"


def fetch_repos():
    url = f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=pushed"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def pretty_name(name):
    if name.lower() in TITLES:
        return TITLES[name.lower()]
    return name.replace("-", " ").replace("_", " ").title()


def strip_title(desc, name):
    """Drop a leading "Name — " from a description that repeats the project name."""
    desc = (desc or "").strip()
    m = re.match(r"\s*" + re.escape(name) + r"\s*[—–:-]\s*", desc, re.I)
    if m and desc[m.end():]:
        rest = desc[m.end():]
        return rest[0].upper() + rest[1:]
    return desc


def cell(text):
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def build_table(repos):
    rows = []
    for r in repos:
        if r.get("private") or r.get("fork") or r.get("archived"):
            continue
        if r["name"].lower() in SKIP:
            continue
        links = []
        site = (r.get("homepage") or "").strip() or WEBSITES.get(r["name"].lower(), "")
        if not site and r.get("has_pages"):
            site = f"https://{USER}.github.io/{r['name']}/"
        if site:
            links.append(f"[{LINK_LABELS.get(r['name'].lower(), 'Visit')}]({site})")
        links.append(f"[Code]({r['html_url']})")
        rows.append(f"| **{cell(pretty_name(r['name']))}** | {cell(strip_title(r.get('description'), pretty_name(r['name']))) or '&nbsp;'} | {' · '.join(links)} |")
    head = "| Project | What it is | Links |\n|---|---|---|"
    return head + "\n" + "\n".join(rows)


def main(path="README.md"):
    readme = open(path, encoding="utf-8").read()
    pattern = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)
    if not pattern.search(readme):
        sys.exit(f"Markers {START} / {END} not found in {path}")
    table = build_table(fetch_repos())
    new = pattern.sub(lambda _: f"{START}\n{table}\n{END}", readme)
    if new != readme:
        open(path, "w", encoding="utf-8").write(new)
        print("README updated")
    else:
        print("No changes")


if __name__ == "__main__":
    main(*sys.argv[1:])
