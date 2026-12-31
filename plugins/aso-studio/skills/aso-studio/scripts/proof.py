"""Build a local campaign proof from rendered media. No script or network access."""
from html import escape
from pathlib import Path
import re

VIEWS = ("Compare", "Gallery", "Store search", "A/B lead", "Mood board", "Quality")
CSS = """
*{box-sizing:border-box}
html{font:16px/1.45 -apple-system,BlinkMacSystemFont,Inter,Arial,sans-serif}
body,h1,h2,h3,p,figure{margin:0}
main{--base:#f8f8f5;--ink:#18191d;--quiet:#626364;--line:#d9dad7;--card:#fff;--link:#1b6147;--warn:#9b4313;
  color-scheme:light;background:var(--base);color:var(--ink);min-height:100vh;padding:0 clamp(16px,3.4vw,60px) 40px}
main:has(#night:checked){--base:#131418;--ink:#f7f7f4;--quiet:#b1b3bc;--line:#34353e;--card:#1e1f24;
  --link:#c1ecae;--warn:#ffbd8a;color-scheme:dark}
header,.line,.row,nav,footer,.choose,.switch{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,.line,footer{justify-content:space-between}
header,footer{border-bottom:1px solid var(--line);padding:19px 0}
header b{font-size:19px;letter-spacing:-.055em}
header b:before{content:'◩';padding-right:8px}
small,footer,.meta,.k,.index{font:500 11px/1.45 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.05em;
  color:var(--quiet);text-transform:uppercase}
main>div{max-width:1200px;margin:auto}
h1,h2,h3{letter-spacing:-.05em;line-height:1.07}
h1{font-size:clamp(35px,4.8vw,64px);margin:8px 0 4px;letter-spacing:-.065em}
h2{font-size:clamp(24px,2.25vw,31px)}
h3{font-size:19px;margin:0 0 8px}
p,li{max-width:65ch;font-size:15px;color:var(--quiet);letter-spacing:-.012em}
p+p{margin-top:10px}
a{color:inherit;text-underline-offset:4px}
a,label{cursor:pointer}
a:hover,label:hover{text-decoration:underline}
a:focus-visible,summary:focus-visible{outline:3px solid #537fe7;outline-offset:3px}
bdi,p,li,small,h1,h2,h3,.meta,figcaption{overflow-wrap:anywhere;min-width:0}
input{position:absolute;width:1px;height:1px;clip-path:inset(50%);overflow:hidden;white-space:nowrap}
.switch{gap:0;padding:3px;border-radius:8px;background:var(--card);border:1px solid var(--line)}
label{font-size:14px;font-weight:600;letter-spacing:-.025em;border-radius:5px;display:inline-block;padding:7px 12px}
.switch label{font-size:12px;padding:5px 12px}
.hero{padding:32px 0 24px;align-items:flex-end}
.hero .meta{text-transform:none;font-size:12px;letter-spacing:.01em}
nav{gap:4px;border-bottom:1px solid var(--line);padding:0 0 14px;margin:0 0 28px}
nav label{color:var(--quiet)}
.choose{gap:5px;margin-bottom:28px}
.choose label{background:var(--card);border:1px solid var(--line)}
.v,.direction,.choose{display:none}
.k{letter-spacing:.09em}
.index{color:var(--ink);margin-bottom:8px;display:block}
.muted{color:var(--quiet)}
.warning{color:var(--warn)}
.go{color:var(--link)}
img{display:block;width:100%;height:auto;border-radius:4% / 2%}
.pic{display:block;position:relative;border-radius:4% / 2%}
.pic:after{position:absolute;content:'';inset:0;border-radius:inherit;box-shadow:inset 0 0 0 1px #8882}
.pic:hover{outline:2px solid var(--ink);outline-offset:2px}
.wide img,.wide{border-radius:8px}
.columns{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:36px}
.columns>article{max-width:376px;min-width:0}
.strip{display:grid;grid-template-columns:repeat(3,minmax(0,120px));gap:8px;margin:20px 0 17px}
.columns .line{align-items:baseline}
.columns p{min-height:4.5em}
.columns .k{display:block;margin:8px 0}
.open{padding:10px 0;font-size:14px}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:25px 15px;max-width:980px;margin:0 auto}
figcaption{display:flex;gap:12px;margin-top:11px;align-items:baseline;font-size:15px;font-weight:600;letter-spacing:-.025em}
.intro{margin:0 0 23px}
.intro h2{margin-bottom:10px}
.intro .line{margin-bottom:8px}
.duo,.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:30px}
.duo{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(20px,4vw,62px)}
.pair{max-width:700px;margin:auto;gap:18px}
.store{width:100%;max-width:418px;padding:20px;border:1px solid var(--line);border-radius:20px;background:var(--card);margin:0 auto}
.store b,.store span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.store b{font-size:20px;letter-spacing:-.04em}
.store span{color:var(--quiet);font-size:15px;margin-top:2px}
.store .strip{margin:17px 0 0}
.store .wide{margin-top:18px}
.stack>*+*{margin-top:26px}
.samples{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin-top:22px}
.samples i{border:1px solid #8885;border-radius:4px;display:block;height:55px}
.samples small{display:block;font-size:11px;margin:5px 0 0}
.samples em{font-size:13px;font-style:normal}
details{border-top:1px solid var(--line);padding-top:16px}
summary{font-size:15px;cursor:pointer;font-weight:600}
details p{margin:10px 0 0;font-size:14px}
ul{padding-left:19px}
li{margin:0 0 7px;font-size:14px}
.metric{display:grid;grid-template-columns:minmax(0,1fr) 60px;gap:8px;margin-bottom:19px;font-size:15px}
.metric small{text-align:right}
progress{width:100%;height:7px;accent-color:var(--ink);grid-column:1/-1}
footer{margin-top:32px;border-top:1px solid var(--line);border-bottom:0}
.hint{margin-top:24px;padding-top:16px;border-top:1px solid var(--line)}
.hint p{font-size:14px}
@media(max-width:1120px){
.columns{gap:20px}.strip{gap:6px}
.columns h2{font-size:22px}
}
@media(max-width:860px){
.columns{grid-template-columns:repeat(2,minmax(0,1fr));gap:28px}
.columns p{min-height:0}
label{font-size:13px;padding:8px 10px}
}
@media(max-width:660px){
.duo,.columns{grid-template-columns:minmax(0,1fr);gap:30px}
.columns>article{width:100%;margin:auto}
.gallery{grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 10px}
header{padding:15px 0}header small{display:none}
.hero{padding:24px 0 19px}.intro .line{gap:4px}
.strip{margin:14px 0}.columns>article+article{padding-top:24px;border-top:1px solid var(--line)}
.choose label{font-size:12px;padding:7px}.choose .k{display:none}
nav{margin-bottom:20px}
figcaption{font-size:13px;gap:6px}
.pair{gap:9px}
.store{padding:14px}
}
"""


def _text(value):
    return escape(str(value), quote=True)


def _heading(text, detail):
    return f'<div class="intro"><h2>{_text(text)}</h2><p>{_text(detail)}</p></div>'


def _info(title, item):
    return f'<section><h3>{_text(title)}</h3><p>{_text(item)}</p></section>'


def _image(path, label, wide=False):
    # Only fixed basenames and validated direction IDs are accepted by the builder.
    return (f'<a class="pic{" wide" if wide else ""}" href="{path}" target="_blank" rel="noopener">'
            f'<img loading="lazy" src="{path}" alt="{_text(label)}"></a>')


def _quality(report):
    metrics = []
    for name, points in report["breakdown"].items():
        limit = int(report["weights"][name])
        points = int(points)
        label = _text(name.replace("_", " ").capitalize())
        metrics.append(f'<div class="metric"><span>{label}</span><small>{points}/{limit}</small>'
                       f'<progress aria-label="{label}" max="{limit}" value="{points}"></progress></div>')
    holds = report["must_fix"] + ["Lead B. " + msg for msg in report.get("variant_review",{}).get("must_fix",[]) if msg not in report["must_fix"]]
    notes = [note for note in report["issues"] if note not in holds]
    checks = ""
    for name, group in (("Required changes", holds), ("Review notes", notes)):
        if group:
            checks += f'<section><h3>{name}</h3><ul>'
            checks += "".join(f'<li>{_text(item)}</li>' for item in group) + "</ul></section>"
    if not checks:
        checks = _info("No automated flags", "Check the actual output at full size and at a glance.")
    gate = "Attestations provided" if report["evidence_ok"] else "Review the supporting evidence"
    return (_heading(f'Layout score {report["score"]}/100', f'Internal target {report["target"]}/100. {gate}.')
            + '<div class="duo"><div>' + "".join(metrics) + '</div><div class="stack">' + checks
            + _info("Human review required", report["scope"]) + '</div></div>')


def _mood(card):
    swatches = ""
    for role, key in (("Ground", "bg"), ("Type", "ink"), ("Accent", "accent"), ("Second", "secondary")):
        tone = card["palette"][key]
        if not re.fullmatch("#[a-fA-F0-9]{6}", tone):
            raise ValueError("Invalid mood board color")
        swatches += (f'<div><i style="background:{tone}"></i><small>{role}</small><em>{tone}</em></div>')
    return (_heading(card["name"], card["rationale"]) + '<div class="duo"><div>'
            + _image(card["id"] + "/mood.jpg", f'{card["name"]} mood board', True)
            + f'<div class="samples">{swatches}</div></div><div class="stack">'
            + _info("Type direction", card["type"]) + _info("Motif", card["motif"])
            + _info("Composition", card["composition"])
            + f'<details open><summary>Supporting art prompt</summary><p>{_text(card["prompt"])}</p>'
              '<p>Check artwork rights. Keep lettering and real app captures separate.</p></details></div></div>')


def _search(plan, images, base, out):
    title = plan.get("title") or plan["brand"]["name"]
    subtitle = plan.get("subtitle") or ""
    name = (f'<b dir="auto">{_text(title)}</b><span dir="auto">{_text(subtitle)}</span>')
    left = f'<div class="store">{name}{images}</div>'
    right = ""
    labels = {"search": "Dedicated search art", "header": "Product page header",
              "universal": "Universal artwork", "feature": "Play feature graphic"}
    for key, label in labels.items():
        pathname = f"{base}/{key}.png"
        if (out / pathname).is_file():
            text = name if key == "search" else ""
            right += f'<div class="store"><h3>{label}</h3>{text}' + _image(pathname, label, True) + '</div>'
    if not right:
        right = _info("Thumbnail check", "Cover the other frames. Can you name the app’s purpose "
                      "and the result it shows? Check the title, line breaks and crop in the store.")
    return (_heading("Store search", "Illustrative placement. Check truncation, layout and artwork "
                     "eligibility in the target store.")
            + f'<div class="duo"><div>{left}</div><div class="stack">{right}</div></div>')


def _lead(out, base, first, variant):
    path = base + "/variant.png"
    if not variant or not (out / path).is_file():
        return _heading("One lead available", "Prepare a second treatment with one controlled change.")
    change = "background color" if variant.get("change") == "accent" else "headline"
    a, b = first["headline"], variant.get("headline") or first["headline"]
    return (_heading("A/B lead", f"Compare the {change} on the first screenshot. "
                     "Measure each version with the same audience and storefront.")
            + '<div class="pair"><figure>' + _image(base + "/screen-01.png", a)
            + f'<figcaption><small>A</small><bdi>{_text(a)}</bdi></figcaption></figure><figure>'
            + _image(path, b) + f'<figcaption><small>B</small><bdi>{_text(b)}</bdi></figcaption>'
              '</figure></div><div class="hint"><p>This is a visual comparison. No experiment has run.</p></div>')


def write(out: Path, plan: dict, cards: list[dict], reports: dict):
    """Write an offline, script-free proof that can travel with the output tree."""
    if len(cards) != 3 or len({c["id"] for c in cards}) != 3:
        raise ValueError("Provide three unique campaign directions")
    controls, rules = [], []

    def radio(group, slug, title, default=False, css=""):
        controls.append(f'<input type="radio" name="{group}" id="{slug}"'
                        + (" checked" if default else "") + ">")
        rules.append(f'#{slug}:checked ~ div label[for="{slug}"]'
                     '{background:var(--ink);color:var(--base)}'
                     f'#{slug}:focus-visible ~ div label[for="{slug}"]'
                     '{outline:3px solid #537fe7;outline-offset:2px}' + css)
        return f'<label for="{slug}">{_text(title)}</label>'

    theme = radio("light", "day", "Light", True) + radio("light", "night", "Dark")
    menu = "".join(radio("view", f"v{i}", name, i == 0,
                         f"#v{i}:checked ~ div .v{i}" + "{display:block}")
                   for i, name in enumerate(VIEWS))
    rules.append("#v0:not(:checked) ~ div .choose{display:flex}")
    options, panels, compare = [], [], []
    for index, card in enumerate(cards):
        base = card["id"]
        if not re.fullmatch("[a-z0-9][a-z0-9-]{0,39}", base):
            raise ValueError("Invalid proof directory name")
        title = _text(card["name"])
        report = reports[base]
        frames = report.get("frames") or plan["shots"]
        pictures = [_image(f"{base}/screen-{n:02}.png", frame.get("alt") or frame["headline"])
                    for n, frame in enumerate(frames, 1)]
        strip = '<div class="strip">' + "".join(pictures[:3]) + '</div>'
        ok = report["passed"] and report.get("variant_review", report)["passed"]
        color = "go" if ok else "warning"
        state = "Layout checks passed" if ok else "Review needed"
        compare.append(
            f'<article><span class="index">0{index+1} / Direction</span><div class="line">'
            f'<h2>{title}</h2><small class="{color}">{_text(report["score"])}/100</small></div>'
            f'{strip}<p>{_text(card["rationale"])}</p><small class="k {color}">{state}</small></article>')
        options.append(radio("direction", f"d{index}", card["name"], index == 0,
                           f"#d{index}:checked ~ div .d{index}" + "{display:block}"))
        gallery = "".join(
            f'<figure>{image}<figcaption><small>{n:02}</small><bdi>{_text(frame["headline"])}</bdi>'
            f'</figcaption></figure>' for n, (image, frame) in enumerate(zip(pictures, frames), 1))
        panels.append(
            f'<article class="direction d{index}"><section class="v v1">'
            f'<div class="intro line"><h2>{title}</h2>'
            f'<a href="{base}/gallery.jpg" target="_blank" rel="noopener">Contact sheet ↗</a></div>'
            f'<div class="gallery">{gallery}</div></section><section class="v v2">'
            + _search(plan, strip, base, out) + '</section><section class="v v3">'
            + _lead(out, base, frames[0], report.get("variant")) + '</section><section class="v v4">'
            + _mood(card) + '</section><section class="v v5">' + _quality(report) + '</section></article>')

    brand = _text(plan["brand"]["name"])
    store = "App Store" if plan["platform"] == "apple" else "Google Play"
    state = "Demo only" if plan["source_kind"] == "demo" else "Draft for review"
    meta = " · ".join(_text(plan[k]) for k in ("device", "locale", "build"))
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{brand} · Campaign review</title><style>{CSS}{"".join(rules)}</style></head>
<body><main>{"".join(controls)}<div><header><div class="row"><b>ASO Studio</b>
<small>2.0 / Campaign review</small></div><div class="switch">{theme}</div></header>
<div class="hero line"><div><div class="k">{store} / <span class="warning">{state}</span></div>
<h1><bdi>{brand}</bdi></h1></div><div class="meta">{meta}</div></div>
<nav aria-label="Views">{menu}</nav><div class="choose"><span class="k">Direction</span>{"".join(options)}</div>
<section class="v v0"><div class="columns">{"".join(compare)}</div>
<div class="hint"><p>Opening frames at up to 120 px each. Select a frame for full resolution.
Scores describe layout checks. Confirm readability and the claims behind each frame yourself.</p></div></section>
{"".join(panels)}<footer><span>{state} · Human review required</span><span>barKHODE / ASO Studio</span></footer>
</div></main></body></html>"""
    (out / "review.html").write_text(html, encoding="utf-8")
