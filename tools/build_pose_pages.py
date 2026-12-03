#!/usr/bin/env python3
"""Build the guide pages, plus the sitemap and the llms.txt guide lists.

- poses/<slug>.html for every tools/poses/<slug>.json
- exercises/<slug>.html for every exercise the pose guides use (copy in tools/exercises.json)
- fixes/<slug>.html for every tools/fixes/<slug>.json
- guides/<slug>.html for every tools/guides/<slug>.json (question pages: sections of rows, cards, lists, links)
- exercises/index.html, fixes/index.html and guides/index.html

Run from anywhere: python3 tools/build_pose_pages.py
Page style, layout and nav/footer live in tools/partials.html. Copy lives in the JSON files.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
SITE = "https://posewise.app"
UPDATED = "2026-12-03"
UPDATED_TEXT = "November 3, 2026"

# Home page grid order, so "More guides" and llms.txt read in the same order as the site.
ORDER = ["downward-dog", "warrior-2", "warrior-1", "upward-dog", "chair", "crescent-lunge",
         "extended-side-angle", "goddess", "triangle", "tree", "cobra", "bridge", "mountain", "childs-pose"]


def partial(name):
    text = (TOOLS / "partials.html").read_text()
    return re.search(rf"<!-- {name} -->\n(.*?)\n(?=<!-- |\Z)", text, re.S).group(1)


def esc(text):
    """Copy may contain <b>/<a> markup on purpose; only escape ampersands that aren't entities."""
    return re.sub(r"&(?!\w+;|#\d+;)", "&amp;", text)


def row(r):
    return (f'      <li><a class="name" href="#{r["fix"]}">{esc(r["name"])}</a>'
            f'<span class="good">{esc(r["good"])}</span>'
            f'<span class="target">{esc(r["target"])}<small>{esc(r["small"])}</small></span></li>\n')


EXERCISES = json.loads((TOOLS / "exercises.json").read_text())


def exercise(e):
    x = EXERCISES[e["id"]]
    return (f'<li><a href="/exercises/{x["slug"]}"><img src="/assets/ex/{e["id"]}.webp" alt="" width="160" height="160" loading="lazy">'
            f'<div class="cap">{esc(e["name"])}<span>{esc(e["dose"])}</span></div></a></li>')


def fix(f):
    return f'''  <section class="fix" id="{f["id"]}">
    <p class="say"><b>{esc(f["action"])}</b>, and {esc(f["outcome"])}</p>
    <p class="why">{esc(f["why"])}</p>
    <ul class="try">{"".join(exercise(e) for e in f["exercises"])}</ul>
    <p class="cue">{esc(f["cue"])}</p>
  </section>

'''


def short_question(q, name):
    for suffix in (f" in {name}", f" in a {name}"):
        q = q.replace(suffix, "")
    return q


def page(p, others):
    url = f'{SITE}/poses/{p["slug"]}'
    name = p["name"]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": f'How to Improve Your {name}: {len(p["fixes"])} Fixes',
         "description": p["og_description"], "image": f'{SITE}{p["hero"]}',
         "datePublished": p.get("published", UPDATED), "dateModified": UPDATED,
         "author": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "publisher": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "about": {"@type": "Thing", "name": p["about"]}, "mainEntityOfPage": url},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Posewise", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Poses", "item": f"{SITE}/#poses"},
            {"@type": "ListItem", "position": 3, "name": name, "item": url}]},
        {"@type": "SoftwareApplication", "name": "Posewise", "operatingSystem": "iOS",
         "applicationCategory": "HealthApplication",
         "description": "An iPhone app that uses the camera to check yoga pose alignment, gives live spoken corrections, and builds a six-minute daily workout of the exercises you need.",
         "url": f"{SITE}/"},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"],
             "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", f["a"])}} for f in p["faq"]]},
    ]}
    details = "".join(
        f'  <details>\n    <summary>{esc(short_question(f["q"], name))}</summary>\n    <p>{esc(f["a"])}</p>\n  </details>\n'
        for f in p["faq"])
    more = " · ".join(f'<a href="/poses/{o["slug"]}">{esc(o["name"])}</a>' for o in others)
    cues = f'  <p class="cueonly" id="cues">{esc(p["cues"])}</p>\n\n' if p.get("cues") else ""
    title = f'How to Improve Your {name}: {len(p["fixes"])} Fixes — Posewise'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title, quote=False)}</title>
<meta name="description" content="{html.escape(p["meta_description"])}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="How to Improve Your {html.escape(name)}">
<meta property="og:description" content="{html.escape(p["og_description"])}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
{partial("STYLE").replace("{hero}", p["hero"])}
</head>
<body>

{partial("NAV")}

<main class="wrap">
  <header>
    <p class="kicker">Pose guide</p>
    <h1>How to improve your {esc(name)}</h1>
    <p class="lede">{esc(p["lede"])}</p>
    <div class="hero" role="img" aria-label="{html.escape(p["hero_alt"])}"></div>
  </header>

  <h2 id="rubric">The rubric</h2>
  <p class="sub">{esc(p["rubric_intro"])}</p>
  <ul class="rubric">
{"".join(row(r) for r in p["rubric"])}  </ul>

  <h2>What’s holding it back</h2>

{"".join(fix(f) for f in p["fixes"])}{cues}  <section class="app" id="check-your-form">
    <h2>Not sure which one is yours?</h2>
    <p>Posewise watches your {esc(name)} through your iPhone camera, tells you which of these is holding you back, and builds a six-minute daily plan to fix it. Video never leaves your phone.</p>
    <a class="btn" href="https://apps.apple.com/app/id6829785525" rel="noopener">Download on the App Store</a>
    <p class="small">Free on the App Store · iPhone</p>
  </section>

  <h2>Quick answers</h2>
{details}
  <p class="meta">Updated {UPDATED_TEXT} · General information, not medical advice.<br>More pose guides: {more}</p>
</main>

{partial("FOOTER")}

</body>
</html>
'''


APP_LD = {"@type": "SoftwareApplication", "name": "Posewise", "operatingSystem": "iOS",
          "applicationCategory": "HealthApplication",
          "description": "An iPhone app that uses the camera to check yoga pose alignment, gives live spoken corrections, and builds a six-minute daily workout of the exercises you need.",
          "url": f"{SITE}/", "downloadUrl": "https://apps.apple.com/app/id6829785525",
          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}


def head(title, description, url, og_title, og_description, ld, hero):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title, quote=False)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{html.escape(og_title)}">
<meta property="og:description" content="{html.escape(og_description)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
{partial("STYLE").replace("{hero}", hero)}
</head>
<body>

{partial("NAV")}

<main class="wrap">
'''


def tail(more, updated=UPDATED_TEXT):
    return f'''  <p class="meta">Updated {updated} · General information, not medical advice.<br>{more}</p>
</main>

{partial("FOOTER")}

</body>
</html>
'''


def crumbs(*items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def faq_ld(faq):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["q"],
         "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", f["a"])}} for f in faq]}


def faq_html(faq):
    return "".join(f'  <details>\n    <summary>{esc(f["q"])}</summary>\n    <p>{esc(f["a"])}</p>\n  </details>\n' for f in faq)


def cta(heading, body):
    return f'''  <section class="app" id="check-your-form">
    <h2>{heading}</h2>
    <p>{body}</p>
    <a class="btn" href="https://apps.apple.com/app/id6829785525" rel="noopener">Download on the App Store</a>
    <p class="small">Free on the App Store · iPhone</p>
  </section>

'''


def ex_card(eid):
    x = EXERCISES[eid]
    return exercise({"id": eid, "name": x["name"], "dose": x["dose"]})


def pose_fix(poses, ref):
    slug, fid = ref.split("#")
    return poses[slug], next(f for f in poses[slug]["fixes"] if f["id"] == fid)


def helps_rows(pairs):
    """'Where it helps' rows, one per pose: pose art, pose name, and the pose guide's own promise for each fix."""
    by_pose = {}
    for pose, f in pairs:
        by_pose.setdefault(pose["slug"], (pose, []))[1].append(f)
    rows = ""
    for pose, fs in by_pose.values():
        outcome = "; ".join(f["outcome"].rstrip(".") for f in fs) + "."
        rows += (f'    <li><a href="/poses/{pose["slug"]}#{fs[0]["id"]}"><img src="{pose["hero"]}" alt="" width="64" height="64" loading="lazy">'
                 f'<span><b>{esc(pose["name"])}</b>{esc(outcome[0].upper() + outcome[1:])}</span></a></li>\n')
    return rows


def and_list(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def exercise_page(x, uses, fixes, others):
    url = f'{SITE}/exercises/{x["slug"]}'
    name = x["name"]
    pose_names = list(dict.fromkeys(pose["name"] for pose, _ in uses))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "HowTo", "name": f"How to do {name.lower()}", "description": x["lede"],
         "image": f'{SITE}/assets/ex/{x["id"]}.webp',
         "step": [{"@type": "HowToStep", "position": i + 1, "text": t} for i, t in enumerate(x["steps"])]},
        crumbs(("Posewise", f"{SITE}/"), ("Exercises", f"{SITE}/exercises/"), (name, url)),
        APP_LD,
    ]}
    steps = "".join(f"    <li>{esc(t)}</li>\n" for t in x["steps"])
    helps = helps_rows(uses)
    things = "one thing" if len(uses) == 1 else f"{len(uses)} things"
    related = ""
    if fixes:
        related = '  <h2>Common problems it helps</h2>\n  <ul class="qlinks">\n' + "".join(
            f'    <li><a href="/fixes/{q["slug"]}">{esc(q["question"])}</a></li>\n' for q in fixes) + "  </ul>\n\n"
    more = " · ".join(f'<a href="/exercises/{o["slug"]}">{esc(o["name"])}</a>' for o in others)
    return head(f'{name}: How To, and the Yoga Poses It Helps — Posewise',
                f'{x["lede"]} How to do it, and the yoga poses it helps.', url,
                f'{name}: how to, and the yoga poses it helps', x["lede"], ld, "") + f'''  <header>
    <p class="kicker"><a href="/exercises/">Exercise</a> · {x["kind"]}</p>
    <h1>{esc(name)}</h1>
    <p class="lede">{esc(x["lede"])}</p>
    <div class="exhero"><img src="/assets/ex/{x["id"]}.webp" alt="{html.escape(name)}, illustrated" width="320" height="320"></div>
    <p class="dose"><b>{esc(x["dose"])}</b> in a Posewise session</p>
  </header>

  <h2>How to do it</h2>
  <ol class="steps">
{steps}  </ol>
  <p class="feel"><b>Where you should feel it.</b> {esc(x["feel"])}</p>

  <h2>Where it helps your yoga</h2>
  <p class="sub">Posewise prescribes it for {things} it checks in {and_list(pose_names)}.</p>
  <ul class="helps">
{helps}  </ul>

{related}{cta("Is this the exercise you need?", "Posewise checks your poses with your iPhone camera, finds what’s holding them back, and builds a six-minute daily plan from exercises like this one. Video never leaves your phone.")}''' + tail(f"More exercises: {more}")


def cause(c):
    return f'''  <section class="fix" id="{c["id"]}">
    <p class="say"><b>{esc(c["action"])}</b>, and {esc(c["outcome"])}</p>
    <p class="why">{esc(c["why"])}</p>
    <p class="check"><b>Quick check.</b> {esc(c["check"])}</p>
    <ul class="try">{"".join(ex_card(e) for e in c["exercises"])}</ul>
  </section>

'''


def fix_page(q, poses, others):
    url = f'{SITE}/fixes/{q["slug"]}'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": q["question"], "description": q["meta_description"],
         "image": f'{SITE}{q["hero"]}', "datePublished": q["published"], "dateModified": UPDATED,
         "author": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "publisher": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "mainEntityOfPage": url},
        crumbs(("Posewise", f"{SITE}/"), ("Common fixes", f"{SITE}/fixes/"), (q["question"], url)),
        APP_LD,
        faq_ld(q["faq"]),
    ]}
    n = len(q["causes"])
    heading = "The usual cause" if n == 1 else f'The {["two", "three", "four"][n - 2]} usual causes'
    meanwhile = "".join(f"    <li>{esc(m)}</li>\n" for m in q["meanwhile"])
    helps = helps_rows(pose_fix(poses, r) for r in q["poses"])
    more = " · ".join(f'<a href="/fixes/{o["slug"]}">{esc(o["question"])}</a>' for o in others)
    return head(f'{q["title"]} — Posewise', q["meta_description"], url, q["question"],
                q["meta_description"], ld, q["hero"]) + f'''  <header>
    <p class="kicker"><a href="/fixes/">Common fix</a></p>
    <h1>{esc(q["question"])}</h1>
    <p class="lede">{esc(q["answer"])}</p>
    <div class="hero" role="img" aria-label="{html.escape(q["hero_alt"])}"></div>
  </header>

  <h2>{heading}</h2>

{"".join(cause(c) for c in q["causes"])}  <h2>In the pose, meanwhile</h2>
  <ul class="meanwhile">
{meanwhile}  </ul>

  <h2>The pose guides</h2>
  <ul class="helps">
{helps}  </ul>

{cta("Not sure which one is yours?", "Posewise measures your poses through your iPhone camera, tells you what’s holding them back, and builds a six-minute daily plan to fix it. Video never leaves your phone.")}  <h2>Quick answers</h2>
{faq_html(q["faq"])}''' + tail(f"More fixes: {more}")


def guide_section(s):
    out = f'  <h2>{esc(s["h2"])}</h2>\n'
    if s.get("sub"):
        out += f'  <p class="sub">{esc(s["sub"])}</p>\n'
    if s.get("rows"):
        out += '  <ul class="rubric">\n' + "".join(
            f'      <li><span class="name">{esc(r["name"])}</span><span class="good">{esc(r["good"])}</span>'
            + (f'<span class="target">{esc(r["target"])}<small>{esc(r["small"])}</small></span>' if r.get("target") else "")
            + "</li>\n" for r in s["rows"]) + "  </ul>\n"
    for c in s.get("cards", []):
        out += (f'  <section class="fix">\n    <p class="say"><b>{esc(c["title"])}</b></p>\n'
                f'    <p class="why">{esc(c["body"])}</p>\n'
                f'    <p class="check"><b>{esc(c["label"])}</b> {esc(c["note"])}</p>\n  </section>\n')
    if s.get("list"):
        out += '  <ul class="meanwhile">\n' + "".join(f"    <li>{esc(m)}</li>\n" for m in s["list"]) + "  </ul>\n"
    if s.get("links"):
        out += '  <ul class="qlinks">\n' + "".join(
            f'    <li><a href="{k["href"]}">{esc(k["text"])}</a></li>\n' for k in s["links"]) + "  </ul>\n"
    return out + "\n"


def long_date(iso):
    y, m, d = (int(n) for n in iso.split("-"))
    return f'{["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][m - 1]} {d}, {y}'


def guide_page(g, others):
    url = f'{SITE}/guides/{g["slug"]}'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": g["question"], "description": g["meta_description"],
         "image": f"{SITE}/assets/og.jpg", "datePublished": g["published"], "dateModified": g.get("updated", g["published"]),
         "author": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "publisher": {"@type": "Organization", "name": "Posewise", "url": f"{SITE}/"},
         "mainEntityOfPage": url},
        crumbs(("Posewise", f"{SITE}/"), ("Guides", f"{SITE}/guides/"), (g["question"], url)),
        APP_LD,
        faq_ld(g["faq"]),
    ]}
    more = " · ".join(f'<a href="/guides/{o["slug"]}">{esc(o["question"])}</a>' for o in others)
    return head(f'{g["title"]} — Posewise', g["meta_description"], url, g["question"],
                g["meta_description"], ld, "") + f'''  <header>
    <p class="kicker"><a href="/guides/">Guide</a></p>
    <h1>{esc(g["question"])}</h1>
    <p class="lede">{esc(g["answer"])}</p>
  </header>

{"".join(guide_section(s) for s in g["sections"])}{cta(g["cta"]["heading"], g["cta"]["body"])}  <h2>Quick answers</h2>
{faq_html(g["faq"])}''' + tail(f"More guides: {more}", long_date(g.get("updated", g["published"])))


def check_guide(g):
    """Every internal link in a guide must point at a page that exists."""
    for href in re.findall(r'href=\\?"(/[^"#\\]*)', json.dumps(g, ensure_ascii=False)):
        path = href.strip("/")
        assert not path or (ROOT / f"{path}.html").exists() or (ROOT / path / "index.html").exists() \
            or (TOOLS / f"{path}.json").exists() or path == "guides", f'{g["slug"]}: broken link {href}'


def index_page(path, title, h1, lede, description, items, ld_name):
    url = f"{SITE}/{path}/"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": ld_name, "description": description, "url": url},
        crumbs(("Posewise", f"{SITE}/"), (ld_name, url))]}
    return head(title, description, url, h1, description, ld, "") + f'''  <header>
    <p class="kicker">Posewise guides</p>
    <h1>{h1}</h1>
    <p class="lede">{lede}</p>
  </header>

{items}
{cta("Find out which ones you need", "Posewise checks your poses with your iPhone camera and builds a six-minute daily plan from the exercises that target what it finds. Video never leaves your phone.")}''' + tail('<a href="/guides/">Guides</a> · <a href="/#poses">Pose guides</a> · <a href="/exercises/">Exercises</a> · <a href="/fixes/">Common fixes</a>')


def check_fix(q, poses):
    for c in q["causes"]:
        assert len(c["exercises"]) == 2, f'{q["slug"]}: {c["id"]} needs exactly two exercises'
        for e in c["exercises"]:
            assert e in EXERCISES, f'{q["slug"]}: unknown exercise {e}'
    for r in q["poses"]:
        slug, fid = r.split("#")
        assert slug in poses and any(f["id"] == fid for f in poses[slug]["fixes"]), f'{q["slug"]}: missing pose fix {r}'
    assert (ROOT / q["hero"].lstrip("/")).exists(), f'{q["slug"]}: missing hero {q["hero"]}'


def check(p):
    anchors = {f["id"] for f in p["fixes"]} | ({"cues"} if p.get("cues") else set())
    for r in p["rubric"]:
        assert r["fix"] in anchors, f'{p["slug"]}: rubric row {r["name"]} links to missing #{r["fix"]}'
    for f in p["fixes"]:
        assert len(f["exercises"]) == 2, f'{p["slug"]}: {f["id"]} needs exactly two exercises'
        for e in f["exercises"]:
            assert (ROOT / "assets/ex" / f'{e["id"]}.webp').exists(), f'{p["slug"]}: missing assets/ex/{e["id"]}.webp'
    assert (ROOT / p["hero"].lstrip("/")).exists(), f'{p["slug"]}: missing hero {p["hero"]}'


def main():
    poses = {}
    for path in sorted((TOOLS / "poses").glob("*.json")):
        p = json.loads(path.read_text())
        check(p)
        poses[p["slug"]] = p
    ordered = [poses[s] for s in ORDER if s in poses] + [p for s, p in poses.items() if s not in ORDER]
    for p in ordered:
        others = [o for o in ordered if o is not p]
        (ROOT / "poses" / f'{p["slug"]}.html').write_text(page(p, others))

    fixes = [json.loads(path.read_text()) for path in sorted((TOOLS / "fixes").glob("*.json"))]
    for q in fixes:
        check_fix(q, poses)
    (ROOT / "fixes").mkdir(exist_ok=True)
    for q in fixes:
        (ROOT / "fixes" / f'{q["slug"]}.html').write_text(fix_page(q, poses, [o for o in fixes if o is not q]))

    # Exercise pages: every exercise a pose guide uses, in the order the guides first use them.
    uses = {}
    for p in ordered:
        for f in p["fixes"]:
            for e in f["exercises"]:
                assert e["id"] in EXERCISES, f'{p["slug"]}: {e["id"]} missing from tools/exercises.json'
                uses.setdefault(e["id"], []).append((p, f))
    exercises = [dict(EXERCISES[eid], id=eid) for eid in uses]
    (ROOT / "exercises").mkdir(exist_ok=True)
    for x in exercises:
        related = [q for q in fixes if any(x["id"] in c["exercises"] for c in q["causes"])]
        (ROOT / "exercises" / f'{x["slug"]}.html').write_text(
            exercise_page(x, uses[x["id"]], related, [o for o in exercises if o is not x]))

    groups = ""
    for kind in ("Strength", "Flexibility", "Mobility"):
        group = sorted((x for x in exercises if x["kind"] == kind), key=lambda x: x["name"])
        groups += f'  <h2>{kind}</h2>\n  <ul class="grid">\n' + "".join(
            f'    <li><a href="/exercises/{x["slug"]}"><img src="/assets/ex/{x["id"]}.webp" alt="" width="160" height="160" loading="lazy">'
            f'<span>{esc(x["name"])}</span></a></li>\n' for x in group) + "  </ul>\n"
    (ROOT / "exercises" / "index.html").write_text(index_page(
        "exercises", "Exercises That Improve Your Yoga Poses — Posewise", "Exercises for better poses",
        f"The {len(exercises)} strength, flexibility and mobility exercises behind the Posewise pose guides, each with how to do it and the poses it helps.",
        f"{len(exercises)} strength, flexibility and mobility exercises that fix common yoga pose problems, with how-tos and the poses each one helps.",
        groups, "Exercises"))
    fix_list = '  <ul class="qlinks big">\n' + "".join(
        f'    <li><a href="/fixes/{q["slug"]}">{esc(q["question"])}</a></li>\n' for q in fixes) + "  </ul>\n"
    (ROOT / "fixes" / "index.html").write_text(index_page(
        "fixes", "Common Yoga Pose Problems, and How to Fix Them — Posewise", "Common pose problems",
        "Heels that won’t come down, knees that cave in, wrists that ache. What usually causes each one, how to tell, and what to train.",
        "Common yoga pose problems, what usually causes each one, a quick check to tell which, and the exercises that fix it.",
        fix_list, "Common fixes"))

    guides = sorted((json.loads(path.read_text()) for path in (TOOLS / "guides").glob("*.json")), key=lambda g: g["order"])
    (ROOT / "guides").mkdir(exist_ok=True)
    for g in guides:
        check_guide(g)
        (ROOT / "guides" / f'{g["slug"]}.html').write_text(guide_page(g, [o for o in guides if o is not g]))
    guide_list = '  <ul class="qlinks big">\n' + "".join(
        f'    <li><a href="/guides/{g["slug"]}">{esc(g["question"])}</a></li>\n' for g in guides) + "  </ul>\n"
    (ROOT / "guides" / "index.html").write_text(index_page(
        "guides", "Yoga Form and Progress Guides — Posewise", "Form and progress guides",
        "How to tell whether you’re doing a pose right, and whether you’re getting better at it, when you practise on your own.",
        "Plain answers to common home-practice questions: how to check your yoga form without a teacher, and how to tell if you’re improving.",
        guide_list, "Guides"))

    urls = ([f"{SITE}/", f"{SITE}/support"] + [f"{SITE}/guides/"] + [f'{SITE}/guides/{g["slug"]}' for g in guides]
            + [f'{SITE}/poses/{p["slug"]}' for p in ordered]
            + [f"{SITE}/fixes/"] + [f'{SITE}/fixes/{q["slug"]}' for q in fixes]
            + [f"{SITE}/exercises/"] + [f'{SITE}/exercises/{x["slug"]}' for x in exercises])
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{UPDATED}</lastmod></url>\n" for u in urls)
        + "</urlset>\n")

    llms = (ROOT / "llms.txt").read_text()
    sections = {
        "Guides": "".join(
            f'- [{g["question"]}]({SITE}/guides/{g["slug"]}): {g["llms_summary"]}\n' for g in guides),
        "Pose guides": "".join(
            f'- [How to improve your {p["name"]}]({SITE}/poses/{p["slug"]}): {p["llms_summary"]}\n' for p in ordered),
        "Common fixes": "".join(
            f'- [{q["question"]}]({SITE}/fixes/{q["slug"]}): {q["llms_summary"]}\n' for q in fixes),
        "Exercises": "".join(
            f'- [{x["name"]}]({SITE}/exercises/{x["slug"]}): {x["kind"].lower()}. {x["lede"]}\n' for x in exercises),
    }
    for name, body in sections.items():
        if f"## {name}\n" not in llms:
            llms = llms.replace("\n## About", f"\n## {name}\n\n\n## About")
        llms = re.sub(rf"(## {name}\n\n)(.*?)(\n## )", lambda m: m.group(1) + body + m.group(3), llms, flags=re.S)
    (ROOT / "llms.txt").write_text(llms)
    print(f"built {len(guides)} guide pages, {len(ordered)} pose pages, {len(fixes)} fix pages, {len(exercises)} exercise pages")


if __name__ == "__main__":
    main()
