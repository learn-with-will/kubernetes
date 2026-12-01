"""Regenerate the course's generated files from revamp/outline.json.

    python revamp/build.py

Writes content/topics.json, content/legacy.json and revamp/OUTLINE.md, and, when the
per-chapter sources exist, quiz/questions.json (from revamp/quiz/*.json) and
content/glossary.json (from revamp/glossary/*.json). Checks that every old lesson is used.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = {"concept": "Concept", "task": "How-to", "build": "Project", "troubleshoot": "Fix it"}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    outline = json.loads((ROOT / "revamp" / "outline.json").read_text(encoding="utf-8"))
    chapters = outline["chapters"]
    errors = []

    slugs = [l["slug"] for c in chapters for l in c["lessons"]]
    if len(slugs) != len(set(slugs)):
        errors.append("duplicate lesson slug")
    used = {n for c in chapters for l in c["lessons"] for n in l["from"]}
    missing = sorted(set(range(1, 25)) - used)
    if missing:
        errors.append(f"old lessons not used: {missing}")
    for e in outline["legacy"]:
        for s in e["lessons"]:
            les = next((l for c in chapters for l in c["lessons"] if l["slug"] == s), None)
            if les is None:
                errors.append(f"legacy L{e['n']}: unknown lesson {s}")
            elif e["n"] not in les["from"]:
                errors.append(f"legacy L{e['n']}: {s} does not draw from it")

    topics = [
        {"id": c["id"], "title": c["title"], "blurb": c["blurb"], "order": c["n"],
         "track": c["track"], "lessons": [l["slug"] for l in c["lessons"]]}
        for c in chapters
    ]
    write_json(ROOT / "content" / "topics.json", topics)

    legacy = [
        {"id": f"lesson-{e['n']:02d}", "slug": e["slug"], "title": e["title"], "lessons": e["lessons"]}
        for e in outline["legacy"]
    ]
    write_json(ROOT / "content" / "legacy.json", legacy)

    # Quiz and glossary, assembled from per-chapter sources once they exist.
    quiz_dir = ROOT / "revamp" / "quiz"
    if quiz_dir.exists():
        order = {c["id"]: c["n"] for c in chapters}
        bank = []
        for f in sorted(quiz_dir.glob("*.json"), key=lambda p: order.get(p.stem, 99)):
            bank.extend(json.loads(f.read_text(encoding="utf-8")))
        write_json(ROOT / "quiz" / "questions.json", bank)
    gloss_dir = ROOT / "revamp" / "glossary"
    if gloss_dir.exists():
        terms = []
        for f in sorted(gloss_dir.glob("*.json")):
            terms.extend(json.loads(f.read_text(encoding="utf-8")))
        terms.sort(key=lambda t: t["term"].lower())
        write_json(ROOT / "content" / "glossary.json", terms)

    # Human-readable outline with a status per lesson.
    written = {p.stem for p in (ROOT / "content" / "lessons").glob("*.md")} if (ROOT / "content" / "lessons").exists() else set()
    old = {e["n"]: e["slug"] for e in outline["legacy"]}
    out = ["# Kubernetes course outline", "",
           "Generated from `revamp/outline.json` by `revamp/build.py`. Status: ⬜ to write, ✅ written and checked.", ""]
    for t in outline["tracks"]:
        out += [f"## Track: {t['title']} ({t['level']})", "", f"_{t['blurb']}_", ""]
        for c in (c for c in chapters if c["track"] == t["id"]):
            out += [f"### {c['n']}. {c['title']}", "", f"_{c['blurb']}_", "",
                    "| # | Lesson | Slug | Kind | Content | From (old lessons) | Status |",
                    "|---|---|---|---|---|---|---|"]
            for i, l in enumerate(c["lessons"], 1):
                frm = ", ".join(f"L{n} `{old[n]}`" for n in l["from"]) or "*(new)*"
                status = "✅" if l["slug"] in written else "⬜"
                out.append(f"| {c['n']}.{i} | **{l['title']}** | `{l['slug']}` | {KINDS[l['kind']]} | {l['content']} | {frm} | {status} |")
            out.append("")
    out.append(f"**{len(slugs)} lessons**, {len(written & set(slugs))} written.")
    (ROOT / "revamp" / "OUTLINE.md").write_text("\n".join(out) + "\n", encoding="utf-8")

    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print(f"{len(chapters)} chapters, {len(slugs)} lessons, {len(written & set(slugs))} written; 24 old lessons all used")


if __name__ == "__main__":
    main()
