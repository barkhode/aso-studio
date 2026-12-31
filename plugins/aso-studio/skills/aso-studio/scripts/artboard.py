"""Editable campaign layouts. All geometry uses fractions of the output size.

Only the approved capture supplies product pixels. Art and type stay in separate
layers. Layout choices describe what to enlarge and where the eye lands first.
"""
import base64
import html
import json
import math
import re
from functools import lru_cache
from pathlib import Path

if __package__:
    from .creative import check, color, contrast
else:
    from creative import check, color, contrast

# Negative space, emphasis, alignment and image position change together.
RECIPES = {
    "swiss": ("dial", "console", "reverse", "showcase", "statement", "chart"),
    "editorial": ("portrait", "folio", "exhibit", "portrait", "exhibit", "folio"),
    "panorama": ("horizon", "valley", "horizon", "valley", "horizon", "valley"),
    "playful-3d": ("portrait", "stage", "reverse", "stage", "portrait", "stage"),
    "luxury": ("exhibit", "folio", "portrait", "folio", "exhibit", "portrait"),
    "gamified": ("stage", "reverse", "console", "stage", "showcase", "reverse"),
    "cinematic": ("horizon", "stage", "valley", "horizon", "valley", "stage"),
    "product": ("showcase", "reverse", "chart", "console", "showcase", "reverse"),
}
# (left, top, width, height), in hundredths. Capture is contained, never stretched.
SLOTS = {
    "dial": ((6, 9, 88, 25), (0, 36, 100, 51)),
    "console": ((6, 9, 88, 25), (4, 43, 92, 55)),
    "reverse": ((6, 64, 88, 26), (0, 0, 100, 61)),
    "showcase": ((6, 9, 88, 23), (0, 34, 100, 64)),
    "statement": ((6, 10, 88, 39), (0, 59, 100, 41)),
    "chart": ((6, 10, 88, 23), (4, 37, 92, 47)),
    "portrait": ((5, 13, 90, 19), (6, 35, 88, 48)),
    "exhibit": ((6, 13, 88, 19), (7, 34, 86, 49)),
    "folio": ((5, 65, 90, 18), (6, 12, 88, 49)),
    "horizon": ((6, 70, 88, 23), (7, 10, 86, 54)),
    "valley": ((6, 8, 88, 22), (5, 35, 90, 57)),
    "stage": ((6, 10, 88, 24), (6, 37, 88, 57)),
}


@lru_cache(maxsize=1)
def fonts():
    faces = json.loads((Path(__file__).resolve().parents[1]/"assets/faces.json").read_text())
    parts = []
    for key, name, weight in (("ui", "StudioUI", 400), ("bold", "StudioUI", 700),
                              ("sport", "Sprint", 700), ("note", "Essay", 400)):
        face = faces[key]
        check(base64.b64decode(face, validate=True).startswith(b'wOFF'), "Invalid type resource")
        parts.append(f'@font-face{{font-family:{name};font-weight:{weight};'
                     f'src:url(data:font/woff;base64,{face}) format("woff")}}')
    return "".join(parts)


def box(rect):
    x, y, w, h = rect
    return f"position:absolute;left:{x}%;top:{y}%;width:{w}%;height:{h}%;"


def rect(value, bounds):
    check(isinstance(value, list) and len(value) == 4 and all(type(v) is int for v in value),
          "Use a source pixel rectangle [x,y,width,height]")
    x, y, w, h = value
    check(0 <= x < x+w <= bounds[0] and 0 <= y < y+h <= bounds[1], "Crop or focus outside source")
    return value


def ink(bg, preferred):
    if contrast(bg, preferred) >= 4.5:
        return preferred
    return max(("#101115", "#ffffff"), key=lambda c: contrast(bg, c))


def accent_mark(accent, other, style):
    """Non-verbal signature outside the capture and copy."""
    if style == "playful-3d":
        return f'''<svg class="corner" viewBox="0 0 180 180"><defs><radialGradient id="clay" cx=".3" cy=".2" r=".8">
          <stop stop-color="white"/><stop offset=".32" stop-color="{accent}"/><stop offset="1" stop-color="{other}"/>
          </radialGradient></defs><path d="M40 112Q12 35 85 35T150 94T75 145Z"
          fill="none" stroke="url(#clay)" stroke-width="45" stroke-linejoin="round"/></svg>'''
    if style == "gamified":
        return f'''<svg class="corner" viewBox="0 0 180 180"><path fill="{other}" d="M0 180v-45h45V90h45V45h45V0h45v180Z"/>
          <path fill="{accent}" d="M45 180v-45h45V90h45V45h45v135Z"/></svg>'''
    return ''


def stage(card, i, count, art, crop_style=""):
    """One source maps continuously to up to three adjacent panels."""
    style = card["id"]
    group = min(3, count - i//3*3) if style == "panorama" else 1
    offset = i % 3 if group > 1 else 0
    if art:
        return (f'<img aria-hidden="true" src="{art}" style="position:absolute;object-fit:cover;'
                f'width:{group*100}%;height:100%;left:{-offset*100}%;top:0;{crop_style}">')
    p = card["palette"]
    if style == "panorama":
        return (f'<svg viewBox="0 0 1320 956" preserveAspectRatio="none" style="position:absolute;'
                f'width:{group*100}%;height:100%;left:{-offset*100}%">'
                + ''.join(f'<path fill="none" d="M-10 {j} Q580 {j-310} 1330 {j-60}" stroke="{p["secondary"]}" stroke-width="6"/>'
                          for j in range(570, 890, 37)) + '</svg>')
    if style == "cinematic":
        return f'<div style="position:absolute;inset:0;background:linear-gradient(118deg,{p["secondary"]}88,transparent 46%)"></div>'
    return accent_mark(p['accent'], p['secondary'], style)


def window(src, bounds, crop, focus, slot, size, circle=False, radius=5):
    iw, ih = bounds
    x, y, w, h = crop
    left, top, sw, sh = slot
    W, H = size
    factor = min(sw*W/(100*w), sh*H/(100*h))
    width, height = w*factor*100/W, h*factor*100/H
    place = (left+(sw-width)/2, top+(sh-height)/2, width, height)
    focus_ok = True
    if focus:
        a, b, c, d = rect(focus, bounds)
        focus_ok = x <= a and y <= b and x+w >= a+c and y+h >= b+d
        rad = min(w, h)/2 if circle else min(w/2, h/2, radius*W/(100*factor))
        for px in (a-x, a+c-x):
            for py in (b-y, b+d-y):
                dx, dy = max(rad-px, px-(w-rad), 0), max(rad-py, py-(h-rad), 0)
                if math.hypot(dx, dy) > rad + .001:
                    focus_ok = False
    clip = '50%' if circle else f'{radius}vw'
    body = (f'<div id="ui" style="{box(place)}border-radius:{clip};overflow:hidden">'
            f'<img alt="" src="{src}" style="{box((-100*x/w,-100*y/h,100*iw/w,100*ih/h))}"></div>')
    visible = width*height/10000
    if circle:
        visible *= math.pi/4
    else:
        visible -= (4-math.pi)*min(radius*W/100, w*factor/2, h*factor/2)**2/(W*H)
    return body, visible, focus_ok


def safe_text(text, length=100):
    check(isinstance(text, str) and text.strip() and len(text) <= length, "Check required text and length")
    return html.escape(text)


def demo_mark(plan):
    if plan["source_kind"] != "demo":
        return ""
    return ('<div style="position:absolute;right:1.7vmin;bottom:1.4vmin;font:bold 2.1vmin StudioUI,Arial;'
            'letter-spacing:.09em;border-radius:.7vmin;padding:.55vmin .95vmin;color:white;background:#101116ed">DEMO</div>')


def artboard(plan, card, i, shot, uri, bounds, size, art=None, fixes=()):
    style = card["id"]
    p = card["palette"]
    shots = plan["shots"]
    W, H = size
    wide = W > H
    play = plan["platform"] == "play"
    layout = shot.get('layout', RECIPES[style][i % 6])
    check(layout in SLOTS, "Unknown campaign layout")
    if "vary_layout" in fixes:
        layout = "reverse" if layout != "reverse" else "showcase"
    title, slot = SLOTS[layout]
    reverse = layout in ("reverse", "horizon", "folio")
    if play or W/H > .65:
        title, slot = (((5, 78, 90, 17), (0, 1, 100, 75)) if reverse else
                       ((5, 6, 90, 17), (0, 24, 100, 75)))
    if wide:
        title, slot = (((56, 15, 41, 70), (1, 0, 52, 100)) if reverse else
                       ((3, 15, 41, 70), (47, 0, 52, 100)))
    if "enlarge_ui" in fixes and not wide:
        slot = (0, slot[1], 100, slot[3])
    crop = rect(shot.get('crop', [0, 0, *bounds]), bounds)
    focus = shot.get('focus')
    if focus is not None:
        rect(focus,bounds)
    if "fit" in fixes:
        crop = [0, 0, *bounds]
    circle = shot.get("circle") is True and crop[2] == crop[3] and "fit" not in fixes
    ui, visible, valid = window(uri, bounds, crop, focus, slot, size, circle,
                                0 if play or "fit" in fixes else 6 if layout != 'dial' else 0)
    bg = color(shot.get("background", p["bg"]))
    if "match_brand" in fixes:
        bg = p["bg"]
    fg = ink(bg, p["ink"])
    accent = p["accent"]
    alt = p["secondary"]
    if "boost_contrast" in fixes:
        accent = fg
    if shot.get('alternate'):
        accent, alt = alt, accent
    brand = safe_text(plan["brand"]["name"], 65)
    headline = shot["headline"]
    safe_text(headline)
    lines = headline.splitlines()
    check(1 <= len(lines) <= (2 if play or wide else 3) and all(s.strip() for s in lines),
          "Use up to three lines, two on Play or landscape")
    font = plan.get("font", card["type"])
    check(isinstance(font,str) and re.fullmatch(r"[\w -]{1,55}",font), "Invalid font family")
    # Embedded Latin faces keep headline metrics stable when run on another host.
    face = {"swiss": "Sprint", "editorial": "StudioUI"}.get(style, font) if "font" not in plan else font
    rtl = plan["locale"].split("-")[0] in {"he", "ar", "fa", "ur"}
    if rtl:
        face = plan.get("font", "Arial")
    tight = style=="swiss" and not rtl
    editorial = style=="editorial"
    align = "start" if style in ("panorama","swiss","product","gamified") else "center"
    rich = style in ("panorama","cinematic") or bool(art)
    serif = style in ("luxury", "editorial")
    colored = (not serif and (len(lines)>1 or shot.get('alternate')) and contrast(accent,bg)>=4.5)
    ratio = min(contrast(bg,fg), contrast(bg,accent) if colored else 21)
    html_lines = []
    for n, line in enumerate(lines):
        last = n == len(lines)-1
        face_style = 'font:400 1em/.99 Essay,Georgia,serif;' if last and editorial and not rtl and "font" not in plan else ''
        if last and colored:
            face_style += f'color:{accent};'
        content = html.escape(line)
        if tight:
            content = re.sub(r'(?<=\d)s\b', '<small>s</small>', content)
        html_lines.append(f'<span style="{face_style}">{content}</span>')
    band = ""
    if rich:
        # Keep text on a known solid color, including over panoramic photography.
        band_rect = ((53,0,47,100) if reverse else (0,0,47,100)) if wide else (
            (0,title[1]-3,100,103-title[1]) if reverse else (0,0,100,title[1]+title[3]+2))
        band = f'<div style="{box(band_rect)}background:{bg}"></div>'
    label = safe_text(shot.get("label", f"{i+1:02} / {len(shots):02}"), 40)
    mast = ''
    if not wide and not play and W/H<=.65 and not (reverse and layout!="folio") and not (rich and reverse):
        mast = f'<header><b>{brand}</b><em>{label}</em></header>'
    trim = ''
    if not wide and not play and W/H<=.65:
        if tight and layout in ('console','statement'):
            at = 37 if layout=='console' else 53
            trim = f'<div class="ticks" style="top:{at}%">'+('<i></i>'*51)+'</div>'
        if tight and layout in ('dial','chart','reverse'):
            if contrast(bg,accent) < 1.6:
                accent = fg
            if contrast(bg,alt) < 1.6:
                alt = fg
            trim = '<div class="stride">'+('<b></b><i></i>'*8)+'</div>'
        if (editorial or style=='luxury') and layout in ("portrait","exhibit","folio"):
            trim = '<div class="end"></div>'
        if style=="panorama":
            trim = '<div class="index" style="top:'+('70' if reverse else '9')+'%"></div>'
    headline_size = (32 if tight else 24) if "enlarge_type" not in fixes else 38
    if wide:
        headline_size = 15
    if "fit" in fixes:
        headline_size = min(20,headline_size)
    shadow = "" if play or layout=='dial' or (bg.lower()==shot.get("surface",'').lower()) else "box-shadow:0 2.8vw 5vw -2vw #0005"
    heading = (f'font:{"400" if serif else "700"} {headline_size}vw/{1.14 if rtl else .93 if tight else 1.02} '
               f'"{face}",StudioUI,Arial,sans-serif;letter-spacing:{0 if rtl else -.019 if tight else -.056}em;'
               f'text-align:{align};' + ('text-transform:uppercase;transform:skew(-6deg);' if tight else ''))
    # The untrusted plan only supplies escaped text, validated colors and raster sources.
    body = f'''<!doctype html><html lang="{plan['locale']}" dir="{'rtl' if rtl else 'ltr'}">
    <meta charset="utf-8"><style>{fonts()}
    *{{margin:0;box-sizing:border-box}}body{{background:{bg};color:{fg};overflow:hidden;font:4vw StudioUI,sans-serif}}
    #ui{{{shadow}}}img{{display:block}}
    h1{{{heading}display:flex;flex-direction:column;justify-content:center;{box(title)}}}
    h1 span{{display:block;white-space:pre;flex:none}}h1 small{{font-size:.65em;text-transform:none}}
    header,.ticks,.stride{{position:absolute;left:7%;right:7%;display:flex;align-items:center;justify-content:space-between}}
    header{{top:3.35%;height:4.3%;{'border-bottom:.25vw solid currentColor;padding-bottom:3vw;' if serif else ''}}}
    header b{{font-size:5.65vw;letter-spacing:-.055em;{'transform:skew(-9deg)' if tight else ''}}}
    header em{{font:3.05vw monospace;text-transform:uppercase;letter-spacing:.025em}}
    .corner{{position:absolute;right:-13vw;width:37vw;top:28%;transform:rotate(19deg)}}
    .ticks{{height:2.45%;align-items:end}}.ticks i{{width:.42vw;height:45%;background:currentColor}}
    .ticks i:nth-child(5n+1){{height:100%;width:.68vw}}
    .stride{{bottom:7%;gap:.9vw;transform:skew(-17deg)}}
    .stride b,.stride i{{height:2.8vw;flex:2;background:{accent}}}.stride i{{flex:1;background:{alt}}}
    .end{{position:absolute;left:41%;width:18%;height:.4vw;background:{fg};bottom:8%}}
    .index{{position:absolute;left:0;width:1.4vw;height:18%;background:{accent}}}
    </style><body>{stage(card,i,len(shots),art) if not play else ''}{band}{trim}{mast}
    <h1>{''.join(html_lines)}</h1>{ui}{demo_mark(plan)}</body></html>'''
    meta = dict(layout=layout, visible=round(visible,5),focus_ok=valid,contrast=round(ratio,3),
                brand_match=bg.lower() in [v.lower() for v in [*p.values(),*plan["brand"].get("colors",[])]],
                motif=card["motif"], custom_art=bool(art),crop=crop)
    return body, meta
