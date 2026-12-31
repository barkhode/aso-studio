"""Score a sequence of measured frame layouts. This is a local design lint.

The numbers describe declared geometry and copy. They cannot assess taste,
recognize art, read screenshots or establish the truth of an app feature.
An attestation is a required input, never an output of this module.
"""
from collections import Counter
import math
import re
import unicodedata

if __package__:
    from .listing import CLAIM, PLACEHOLDER, PROMO
else:
    from listing import CLAIM, PLACEHOLDER, PROMO

WEIGHTS = {
    "originality": 20, "typography": 15, "composition": 15, "product_clarity": 15,
    "brand_consistency": 15, "thumbnail_readability": 10, "craftsmanship": 10,
}
# House thresholds for a 120 px wide preview. These are not store specifications.
TYPE_MIN, TYPE_GOAL = .065, .085
UI_MIN, UI_GOAL = .10, .20
CONTRAST_MIN, CONTRAST_GOAL = 3, 4.5
RISK = re.compile(
    r"[★☆⭐🌟]|#\s*\d|\b(?:five|\d[\d.,]*)[\s‐–-]*stars?\b|"
    r"\b(?:rated|rating|ranked|rank|top)\s*(?:no\.?\s*)?\d|"
    r"\b(?:no\.?|number)\s*(?:1|one)\b|"
    r"\b\d(?:[.,]\d+)?\s*(?:/|out of)\s*5\s*(?:stars?|rating)\b|"
    r"\b[0-5][.,]\d+\s*(?:/|out of)\s*5\b|"
    r"\b(?:millions? of|\d[\d.,]*[km]?\+?)\s*(?:users|reviews|downloads|installs)\b|"
    r"\b(?:testimonial|guarantee|guarantees)\b", re.I
)
EMPTY = re.compile(r"(?:none|null|n/?a|pending|tba|unknown|unverified|verified|yes|true|false|ok|approved|[-?.]+)", re.I)


def _norm(text):
    # Join wrapped claims and ignore zero-width formatting marks.
    text = unicodedata.normalize("NFKC", text)
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split()).casefold()


def _validate(frame, i):
    if not isinstance(frame, dict):
        raise ValueError(f"Panel {i} must be an object")
    for name, high in (("contrast", 21), ("font_ratio", 1), ("visible", 1)):
        value = frame.get(name)
        if type(value) not in (int, float) or not 0 <= value <= high or not math.isfinite(value):
            raise ValueError(f"Panel {i} requires a finite {name} between 0 and {high}")
    for name in ("clipped", "focus_ok", "brand_match"):
        if type(frame.get(name)) is not bool:
            raise ValueError(f"Panel {i} requires a boolean {name}")
    for name in ("headline", "layout", "file"):
        if not isinstance(frame.get(name), str) or not _norm(frame[name]):
            raise ValueError(f"Panel {i} requires a nonempty {name}")
    for name in ("alt", "copy", "motif"):
        if not isinstance(frame.get(name, ""), str):
            raise ValueError(f"Panel {i} requires text for {name}")


def _evidence(frame):
    evidence = frame.get("evidence")
    if (frame.get("verified") is not True or not isinstance(evidence, str) or
            not _norm(evidence) or EMPTY.fullmatch(_norm(evidence)) or PLACEHOLDER.search(_norm(evidence))):
        yield "Record the source of the feature and confirm it against this build."
    if not _norm(frame.get("alt", "")):
        yield "Describe the visible feature in alt text."
    for field in ("headline", "copy", "alt"):
        text = _norm(frame.get(field, ""))
        if PLACEHOLDER.search(text):
            yield f"Replace placeholder content in {field}."
        if CLAIM.search(text) or PROMO.search(text) or RISK.search(text):
            yield f"Remove or separately review the rank, rating, promotion or claim in {field}."


def evaluate(frames, target=90):
    """Return a JSON-safe scorecard and 1-based layout repair hints.

    'passed' means the automated checks cleared the threshold. Always verify
    artwork, runtime state, local language, rights and store suitability by hand.
    """
    if not isinstance(frames, (list, tuple)) or not frames:
        raise ValueError("Expected a nonempty sequence of measured frames")
    if type(target) is not int or not 0 <= target <= 100:
        raise ValueError("The review target must be a whole number from 0 to 100")
    for i, frame in enumerate(frames, 1):
        _validate(frame, i)
    n = len(frames)
    layouts = [_norm(f["layout"]) for f in frames]
    motifs = Counter(_norm(f.get("motif", "")) for f in frames)
    titles = [_norm(f["headline"]) for f in frames]
    files = [f["file"] for f in frames]
    issues, geometry, evidence, retry = [], [], [], []
    short = []
    for i, frame in enumerate(frames, 1):
        def flag(message, action=None, hard=False):
            issue = f"Panel {i}. {message}"
            issues.append(issue)
            if hard:
                geometry.append(issue)
            if action:
                hint = {"frame": i, "action": action}
                if hint not in retry:
                    retry.append(hint)

        for reason in _evidence(frame):
            problem = f"Panel {i}. {reason}"
            issues.append(problem)
            evidence.append(problem)
        if frame["clipped"]:
            flag("Fit the headline and protected content within the board.", "fit", True)
        if not frame["focus_ok"]:
            flag("Restore the key UI region in the crop.", "fit", True)
        if frame["visible"] < UI_GOAL:
            flag("Give the UI at least 20% of the board.", "enlarge_ui", frame["visible"] < UI_MIN)
        if frame["contrast"] < CONTRAST_GOAL:
            flag("Increase headline contrast toward 4.5 to 1.", "boost_contrast", frame["contrast"] < CONTRAST_MIN)
        if frame["font_ratio"] < TYPE_GOAL:
            flag("Aim for at least 10.2 px type at 120 px wide.", "enlarge_type", frame["font_ratio"] < TYPE_MIN)
        if not frame["brand_match"]:
            flag("Restore the selected brand palette.", "match_brand")
        # Use character count as a soft density hint, not a rule for any one language.
        short.append(len(frame["headline"].splitlines()) <= 3 and len(titles[i-1]) <= 48)
        if not short[-1]:
            flag("Check line breaks and trim the message at thumbnail size.")
        if titles[i-1] in titles[:i-1]:
            flag("Give this frame a distinct benefit.")
        if files[i-1] in files[:i-1]:
            flag("Review repeated capture. Show a distinct state if possible.")
        if i > 1 and layouts[i-1] == layouts[i-2]:
            flag("Try a different composition from the preceding frame.", "vary_layout")

    def fraction(test):
        return sum(test(f) for f in frames) / n

    # Each category has a measurable proxy. Reusing a layout is fine across
    # nonadjacent panels. A one- or two-panel brief has fewer possible layouts.
    variety = min(1, len(set(layouts)) / min(n, 3))
    transitions = sum(a != b for a, b in zip(layouts, layouts[1:])) / (n-1) if n > 1 else 1
    type_ok = fraction(lambda f: f["font_ratio"] >= TYPE_GOAL)
    contrast_ok = fraction(lambda f: f["contrast"] >= CONTRAST_GOAL)
    ui_ok = fraction(lambda f: f["visible"] >= UI_GOAL)
    # Any weak opening panel is significant, even in a long gallery.
    opening = frames[:3]
    breakdown = {
        "originality": round(12*variety + 4*len(set(titles))/n + 4*len(set(files))/n),
        "typography": round(5*(sum(short)/n + type_ok + contrast_ok)),
        "composition": round(10*fraction(lambda f: f["focus_ok"]) + 5*transitions),
        "product_clarity": round(15*ui_ok),
        "brand_consistency": round(10*fraction(lambda f: f["brand_match"]) + 5*max(motifs.values())/n),
        "thumbnail_readability": 5*all(f["font_ratio"] >= TYPE_GOAL for f in opening)
                                 + 5*all(f["contrast"] >= CONTRAST_GOAL for f in opening),
        "craftsmanship": round(10*fraction(lambda f: not f["clipped"])),
    }
    if len(motifs) > 1:
        issues.append("Check whether the motif change supports the story.")
    score = sum(breakdown.values())
    if score < target:
        issues.append(f"Layout score {score} falls below the internal target of {target}.")
    visual_ok = score >= target and not geometry
    return {
        "score": score, "target": target, "breakdown": breakdown, "weights": WEIGHTS.copy(),
        "visual_ok": visual_ok, "evidence_ok": not evidence, "passed": visual_ok and not evidence,
        "must_fix": geometry + evidence, "issues": issues, "retry": retry,
        "human_review_required": True,
        "scope": ("Layout heuristics and supplied attestations only. Originality measures variation "
                  "within this set. Check actual pixels, every claim, language, rights and store "
                  "preview by hand. No conversion estimate or publication approval."),
    }
