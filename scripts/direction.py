"""Offline art direction for ASO Studio. Recommendations are creative hypotheses."""

from __future__ import annotations

import colorsys
import re


# References describe original design treatments. No outside images or fonts are loaded.
# The palette is a fallback, ordered background, ink, accent and secondary.
LIBRARY = {
    "playful-3d": {
        "name": "Playful 3D", "type": "Nunito",
        "colors": ("#ffeddb", "#322244", "#a12a4f", "#6346b8"),
        "motif": "A single soft sculpture with a recognizable silhouette.",
        "reference": "Look at a clay model photographed on a seamless paper set.",
        "composition": "Introduce one object at the edge. Move closer to the tool it represents. "
                       "Let the actual result fill the third frame.",
        "reason": "A familiar object makes an abstract action easier to recognize.",
        "prompt": "Sculpt one original rounded object in matte clay. Use a high softbox on the "
                  "left, slight material grain and a short contact shadow. Isolate it on transparency.",
    },
    "editorial": {
        "name": "Editorial", "type": "Fraunces",
        "colors": ("#f5f2e9", "#24251f", "#525c28", "#744050"),
        "motif": "A magazine spread with one expressive serif line and quiet margins.",
        "reference": "Study the space around a photograph in a printed feature story.",
        "composition": "Frame the key detail like a portrait. Move the next caption below the image. "
                       "Return to a wider crop so the result has context.",
        "reason": "A slower sequence leaves room to examine the details.",
        "prompt": "Photograph a single folded sheet of unprinted cotton paper in window light. "
                  "Keep the fold at the far right. Leave a broad uninterrupted area for layout.",
    },
    "panorama": {
        "name": "Panorama", "type": "Manrope",
        "colors": ("#142b49", "#f0f5fc", "#aef4cd", "#88b8ff"),
        "motif": "A continuous path crossing three independent panels.",
        "reference": "Follow the sight line across a three-panel landscape print.",
        "composition": "Use one wide backdrop across frames one to three. Let only scenery cross "
                       "the seams. Each task, caption and control stays inside its own panel.",
        "reason": "A continuous path links successive actions while each image remains readable alone.",
        "prompt": "Make a wide cut-paper landscape with one continuous contour running through "
                  "the lower third. Keep details away from the two vertical thirds and leave "
                  "the top half open. No panel borders.",
    },
    "product": {
        "name": "Product detail", "type": "Inter",
        "colors": ("#12161d", "#f7f8fb", "#91baff", "#70e6cf"),
        "motif": "An enlarged control followed by its visible result.",
        "reference": "Use the clarity and close framing of an instrument manual.",
        "composition": "Open with the most recognizable live state. Isolate a single input. "
                       "Pull back to show its effect in the full interface.",
        "reason": "Close crops let the working interface explain the benefit.",
        "prompt": "Prefer a solid background. If a surface is needed, make a plain matte card "
                  "with a single faint bevel along its outside edge. Keep the entire center clear.",
    },
    "cinematic": {
        "name": "Cinematic", "type": "Oswald",
        "colors": ("#0e161f", "#fbf7eb", "#fdb56b", "#94d9e5"),
        "motif": "One source of light across a wide shot, a close detail and a payoff.",
        "reference": "Use the shot changes and controlled lighting of a short film.",
        "composition": "Establish the setting at the edge of the frame. Cut to the decisive "
                       "control, then return to the real outcome with the same light direction.",
        "reason": "A change in scale can connect a real-world setting to a specific action.",
        "prompt": "Create a restrained photographic backdrop in low side light. Use a single "
                  "textured surface, a distant horizon and deep shadow in the center. No people.",
    },
    "swiss": {
        "name": "Swiss grid", "type": "Barlow Condensed",
        "colors": ("#111216", "#f9f8f3", "#daff4c", "#ad9cfe"),
        "motif": "Bold condensed type, aligned numerals and a disciplined baseline.",
        "reference": "Use the legibility of a trackside timing board or a transit timetable.",
        "composition": "Start with one unmistakable action. Align the next two frames to a "
                       "shared grid. Reserve the accent for a change in the app's state.",
        "reason": "A tight grid makes numbers and changes of state quick to compare.",
        "prompt": "Prefer a flat ground. If a motif is needed, draw a small set of parallel "
                  "silkscreen stripes at one outer edge. Leave the rest of the field solid.",
    },
    "gamified": {
        "name": "Gamified", "type": "Space Grotesk",
        "colors": ("#271751", "#fcf7ee", "#fedd60", "#65e3c4"),
        "motif": "A repeating shape that follows one verified progression.",
        "reference": "Use the clear visual stages of a board game path.",
        "composition": "Show a goal, the action and an actual progress state. Keep the same "
                       "shape throughout. Use rewards only when they exist in the capture.",
        "reason": "A short progression can explain what a completed action changes.",
        "prompt": "Create a standalone geometric stepping stone in painted wood, viewed from "
                  "slightly above. Isolate it on transparency. Omit numbers, coins and trophies.",
    },
    "luxury": {
        "name": "Luxury", "type": "Bodoni Moda",
        "colors": ("#f1eee6", "#211f1e", "#70533b", "#3a584a"),
        "motif": "A fine serif and a single material detail with ample breathing room.",
        "reference": "Study the restraint of a museum catalogue and a product still life.",
        "composition": "Leave air around the hero. Use the next frame for a tactile detail, "
                       "then show the complete selection or reservation on screen.",
        "reason": "A restrained backdrop helps the viewer inspect individual materials and choices.",
        "prompt": "Make a still life of an unmarked piece of honed stone cropped to one corner. "
                  "Use diffuse light, a single soft shadow and a plain empty field.",
    },
}

# Signals are deliberately inspectable. Match whole words only and count any word
# once per field so repeating a headline cannot dominate.
_SIGNALS = {
    "product": "utility utilities productivity finance business medical health tools calculator "
               "timer settings scanner automation professional users technical clear practical "
               "functional precise banking editor track manage data app software control",
    "editorial": "magazine news books book music podcast podcasts reading journal journaling "
                 "style lifestyle mindfulness meditation wellness health food recipes creative "
                 "readers writers personal calm quiet reflective story warm thoughtful studio",
    "panorama": "travel maps navigation transport transportation outdoor hiking outdoors "
                "explore journey flights esim travelers travellers runners running cycling ride trip "
                "route path connected motion adventurous worldwide destinations",
    "swiss": "sports fitness athlete athletes workout interval training running gym hiit exercise "
             "timing stopwatch countdown reps timer track tracking analytics statistics pace runners "
             "performance bold precise energetic direct athletic minimal fast technical numbers",
    "gamified": "games game gaming arcade reward rewards quests quest coins challenges streaks "
                "streak habits habit goals progress levels collect players challenge competitive "
                "gamified score daily practice earn unlock",
    "playful-3d": "education learning kids children family parents families preschool toddlers "
                  "toys craft pet pets drawing students playful friendly cute whimsical "
                  "colorful fun mascot cheerful tactile characters",
    "cinematic": "entertainment movies film films photography photo camera video streaming tv "
                 "theater theatre cinema filmmaker filmmakers music audio listeners fans concerts "
                 "dramatic immersive cinematic dark atmospheric rich",
    "luxury": "fashion luxury premium upscale travel boutique hotel jewelry jewellery beauty "
              "retail shopping design interiors watches curated collectors fine elegant refined "
              "sophisticated craft tailored timeless understated",
}
_TERMS = {key: set(words.split()) for key, words in _SIGNALS.items()}
# Keep weak or incomplete briefs useful. These pairs contrast with the lead
# direction. Direct evidence always takes priority over a fallback.
_ALTERNATIVES = {
    "product": ("editorial", "panorama"),
    "editorial": ("product", "luxury"),
    "panorama": ("product", "cinematic"),
    "swiss": ("product", "panorama"),
    "gamified": ("playful-3d", "swiss"),
    "playful-3d": ("gamified", "product"),
    "cinematic": ("editorial", "panorama"),
    "luxury": ("editorial", "product"),
}
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def _words(value):
    if not isinstance(value, str):
        raise ValueError("Use text for the brand brief and screenshot captions")
    return set(re.findall(r"[^\W_]+", value.casefold()))


def _colors(values, field):
    if not isinstance(values, list) or any(
            not isinstance(c, str) or not _HEX.fullmatch(c) for c in values):
        raise ValueError(f"{field} must be a list of #RRGGBB colors")
    return list(dict.fromkeys(c.lower() for c in values))


def _rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5))


def _lum(code):
    def linear(channel):
        n = channel / 255
        return n / 12.92 if n <= .04045 else ((n + .055) / 1.055) ** 2.4

    r, g, b = map(linear, _rgb(code))
    return .2126 * r + .7152 * g + .0722 * b


def _contrast(a, b):
    lo, hi = sorted((_lum(a), _lum(b)))
    return (hi + .05) / (lo + .05)


def _readable(tone, bg, target):
    if _contrast(tone, bg) >= target:
        return tone
    # Move the original color only as far as necessary toward the higher-contrast pole.
    pole = 0 if _contrast("#000000", bg) >= _contrast("#ffffff", bg) else 255
    for step in range(1, 101):
        candidate = "#%02x%02x%02x" % tuple(
            round(v + (pole - v) * step / 100) for v in _rgb(tone))
        if _contrast(candidate, bg) >= target:
            return candidate
    raise ValueError("Unreachable contrast threshold")


def _hue(code):
    return colorsys.rgb_to_hsv(*(v / 255 for v in _rgb(code)))[0]


def _distinct(a, b):
    difference = abs(_hue(a) - _hue(b))
    return min(difference, 1 - difference) > .085


def _palette(style, brand_colors, samples):
    bg, ink, accent, secondary = LIBRARY[style]["colors"]
    # Preserve the dominant neutral where the art direction shares its lightness.
    # Explicit colors take priority over sampled UI pixels.
    colors = list(dict.fromkeys(brand_colors + samples))
    quiet, vivid = [], []
    for value in colors:
        rgb = _rgb(value)
        (vivid if max(rgb) - min(rgb) >= 40 else quiet).append(value)
    if style == "product" and quiet:
        bg = quiet[0]
        if _lum(bg) > .18:
            ink = "#13151b"
    else:
        bg = next((c for c in quiet if abs(_lum(c) - _lum(bg)) <= .07), bg)
    if vivid:
        accent = vivid[0]
        alternatives = vivid[1:] + [secondary, LIBRARY[style]["colors"][2], "#219b91", "#e87d37"]
        secondary = next(c for c in alternatives if _distinct(accent, c))
    return {"bg": bg, "ink": _readable(ink, bg, 4.5),
            "accent": _readable(accent, bg, 3), "secondary": _readable(secondary, bg, 3)}


def _rank(brand, shots):
    copy = set()
    for shot in shots:
        if not isinstance(shot, dict):
            raise ValueError("Each shot must be an object")
        for field in ("headline", "alt"):
            copy.update(_words(shot.get(field, "")))
    evidence = [("category", 10), ("voice", 8), ("audience", 6), ("name", 1)]
    sources = [(field, weight, _words(brand.get(field, ""))) for field, weight in evidence]
    sources.append(("captures", 3, copy))
    ranking = {}
    for style, terms in _TERMS.items():
        hits = [(field, weight, sorted(terms & words)) for field, weight, words in sources]
        rank = sum(weight * min(len(matches), 3) for _, weight, matches in hits)
        # Never copy arbitrary user text into an art prompt or explanation.
        reasons = [field for field, _, matches in hits if matches]
        ranking[style] = (rank, reasons)
    # Preserve the curated order on a tie, including when the brief is empty.
    ordered = sorted(ranking, key=lambda k: ranking[k][0], reverse=True)
    matched = [k for k in ordered if ranking[k][0]] or ["product"]
    return list(dict.fromkeys(matched + list(_ALTERNATIVES[matched[0]]))), ranking


def recommend(plan, samples=None):
    """Return three independent, JSON-ready art briefs in recommended or explicit order.

    samples is an optional list of screen colors in descending order of frequency.
    Brand colors should put the primary accent ahead of secondary colors.
    The optional directions array pins three distinct library IDs.
    """
    if not isinstance(plan, dict):
        raise ValueError("Use a campaign plan object")
    brand, shots = plan.get("brand", {}), plan.get("shots", [])
    if not isinstance(brand, dict) or not isinstance(shots, list):
        raise ValueError("Use a brand object and a shots array")
    colors = _colors(brand.get("colors", []), "brand.colors")
    sampled = _colors([] if samples is None else samples, "samples")
    order, ranking = _rank(brand, shots)
    if "directions" in plan:
        order = plan["directions"]
        if (not isinstance(order, list) or len(order) != 3
                or not all(isinstance(k, str) and k in LIBRARY for k in order)
                or len(set(order)) != 3):
            raise ValueError("Choose three distinct directions from " + ", ".join(LIBRARY))

    result = []
    for style in order[:3]:
        ref = LIBRARY[style]
        palette = _palette(style, colors, sampled)
        _, matches = ranking[style]
        prompt = (ref["prompt"] + " Use " + palette["bg"] + " and " + palette["accent"]
                  + " as color references. Supporting art only. Exclude lettering, logos, "
                    "devices, badges, screens, controls and imitation UI. Use original artwork.")
        result.append({
            "id": style, "name": ref["name"], "rationale": ref["reason"],
            "selection": "explicit" if "directions" in plan else "matched" if matches else "fallback",
            "signals": matches, "palette": palette, "type": ref["type"],
            "motif": ref["motif"], "reference": ref["reference"],
            "composition": ref["composition"], "prompt": prompt,
            "review": "Check rights and provenance before use. Keep generated art separate from the real UI.",
        })
    return result
