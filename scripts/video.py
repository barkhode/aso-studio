#!/usr/bin/env python3
"""Offline edit of real screen recordings. No publishing or network services."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def local(root, name, types):
    p = (root / name).resolve()
    require(root in p.parents and p.is_file() and p.suffix.lower() in types,
            f"Supply a local {types} file within the plan directory: {name}")
    return p


def run(cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                            text=True, errors="replace", timeout=900)
    require(not result.returncode, result.stderr[-1400:] or "Media command failed")
    return result


def probe(p):
    return json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                           "-f", "mov", "-show_format", "-show_streams", "-of", "json", str(p)]).stdout)


def number(x):
    require(type(x) in (float, int) and math.isfinite(x) and x >= 0, "Use nonnegative seconds")
    return x


def label(tmp, key, text, side, size, font, width):
    # Treat captions as data, never as shell arguments or FFmpeg expressions.
    require(isinstance(text, str) and text.strip() and len(text) <= 110 and
            len(text.splitlines()) <= 2 and all(c == "\n" or c.isprintable() for c in text),
            "Use one or two short, printable caption lines")
    require(side in ("top", "bottom"), "position must be top or bottom")
    (tmp / f"{key}.txt").write_text(text.strip(), encoding="utf-8")
    base = f"drawtext={font}:textfile={key}.txt:expansion=none:fontcolor=white"
    # Measure in the render engine, including the selected language and typeface.
    for scale in (1, .88, .76):
        fs = round(size * scale)
        draw = base + f":fontsize={fs}:line_spacing={fs//5}"
        log = run(["ffmpeg", "-hide_banner", "-v", "info", "-f", "lavfi", "-i",
                   "color=black:s=4096x360", "-vf", draw + ":x=32:y=32,bbox=min_val=32",
                   "-frames:v", "1", "-f", "null", "-"], tmp).stderr
        m = re.search(r"crop=(\d+):(\d+):", log)
        if m and int(m[1]) <= .87 * width:
            y = "h*0.09" if side == "top" else "h*0.90-text_h"
            return draw + f":x=(w-text_w)/2:y={y}:box=1:boxcolor=black@0.83:boxborderw={fs//3}"
    raise ValueError(f"Caption {key} is too wide. Shorten it or insert one line break.")


def render(plan, outdir):
    plan, out = Path(plan).resolve(), Path(outdir).absolute()
    d = json.loads(plan.read_text(encoding="utf-8"))
    platform, device, kind = d["platform"], d["device"], d["source_kind"]
    apple = platform == "apple"
    require((platform, device) in (("apple", "iphone"), ("apple", "ipad"), ("play", "phone")),
            "Use apple/iphone, apple/ipad or play/phone")
    require(kind in ("device", "demo"), "Declare source_kind device or demo")
    for k in ("build", "locale"):
        require(isinstance(d[k], str) and d[k].strip(), "Provide " + k)
    require(isinstance(d["clips"], list) and 0 < len(d["clips"]) <= 20, "Expected 1–20 clips")
    orientation = d.get("orientation", "portrait")
    require(orientation in ("portrait", "landscape"), "Bad orientation")
    frames = [round(number(c["duration"])*30) for c in d["clips"]]
    total = sum(frames) / 30
    require(min(frames) >= 15, "Use at least half a second per cut")
    if apple:
        require(15 <= total <= 30, "Apple requires 15–30 seconds")
        require(15 <= sum(c["duration"] for c in d["clips"]) <= 30, "Check unrounded duration")
    else:
        require(1 <= total <= 180, "Local Play editing preset supports 1–180 seconds")
    poster = number(d.get("poster", min(5, total / 2)))
    require(poster < total, "Poster is outside the edit")
    poster = min(round(poster * 30), sum(frames)-1) / 30
    require(not out.exists(), "Choose a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    warnings, sources, graph = [], [], []
    if kind == "demo":
        warnings.append("DEMO ONLY. Do not submit. Replace with verified device recordings.")
    if not apple and total > 30:
        warnings.append("Play autoplay can stop at 30 seconds.")
    with tempfile.TemporaryDirectory(dir=out.parent) as wd:
        tmp = Path(wd)
        files = tmp / "deliver"
        files.mkdir()
        movie = files / ("demo-preview.mp4" if kind == "demo" else "preview.mp4")
        font = "font=Sans"
        if d.get("font"):
            shutil.copyfile(local(plan.parent, d["font"], [".ttf", ".otf"]), tmp / "face.ttf")
            font = "fontfile=face.ttf"
        args = ["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-filter_complex_threads", "3"]
        w = h = None
        hashes = {}
        for i, (clip, n) in enumerate(zip(d["clips"], frames)):
            start = number(clip.get("start", 0))
            src = local(plan.parent, clip["file"], [".mov", ".mp4", ".m4v"])
            streams = probe(src)["streams"]
            v = next((s for s in streams if s["codec_type"] == "video" and
                      not s["disposition"]["attached_pic"]), None)
            require(v and int(v.get("nb_frames", 0)) > 1, "Use a finalized video recording")
            require(start + n/30 <= float(v["duration"]) + .02, f"Clip {i+1} exceeds its source")
            require(v.get("color_transfer") not in ("smpte2084","arib-std-b67"),
                    "Re-export HDR to SDR before editing")
            a, b = v["width"], v["height"]
            if any(int(x.get("rotation", 0)) % 180 for x in v.get("side_data_list", [])):
                a, b = b, a
            require((a < b) == (orientation == "portrait"), f"Wrong orientation in clip {i+1}")
            if w is None:
                if apple:
                    w, h = (886, 1920) if device == "iphone" else (1200, 1600)
                    if orientation == "landscape":
                        w, h = h, w
                else:
                    scalar = min(1080 / min(a,b), 2560 / max(a,b))
                    w, h = round(a * scalar / 2)*2, round(b * scalar / 2)*2
            mismatch = abs((a/b)/(w/h)-1)
            require(mismatch < (.13 if apple else .005), "Re-capture with matching device aspect")
            if mismatch > .015:
                warnings.append(f"Clip {i+1} has visible padding. Review it or re-capture.")
            if a < w or b < h:
                warnings.append(f"Clip {i+1} upscaled from {a}×{b}. Prefer native resolution.")
            if src not in hashes:
                hashes[src] = digest(src)
            sources.append(dict(file=src.name, sha256=hashes[src], start=start, frames=n,
                                size=[a,b], caption=clip.get("caption","")))
            args += ["-ss", str(start), "-t", str(n/30 + .25), "-threads", "2",
                     "-protocol_whitelist", "file", "-f", "mov", "-i", str(src)]
            steps = ["setpts=PTS-STARTPTS", "fps=30", f"trim=end_frame={n}", "setpts=N/(30*TB)",
                     f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos",
                     f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x151515", "setsar=1", "format=yuv420p"]
            if clip.get("caption"):
                if n < 60 or len(clip["caption"]) > n/30*17:
                    warnings.append(f"Check caption reading time in clip {i+1}.")
                steps.append(label(tmp, f"caption{i}", clip["caption"], clip.get("position","bottom"),
                                   min(w, h)*.049, font, w))
            graph.append(f"[{i}:{v['index']}]" + ",".join(steps) + f"[s{i}]")
        merge = "".join(f"[s{i}]" for i in range(len(frames))) + f"concat=n={len(frames)}:v=1:a=0"
        if kind == "demo":
            merge += ",drawtext=font=Sans:text='DEMO ONLY':fontcolor=white:fontsize=" + str(round(min(w,h)*.032))
            merge += ":x=w*0.05:y=h*0.029:box=1:boxcolor=black@0.8:boxborderw=9"
        graph.append(merge + "[v]")
        if d.get("audio"):
            audio = local(plan.parent, d["audio"], [".wav",".mp3",".m4a",".aac",".flac"])
            fmt = {".m4a":"mov"}.get(audio.suffix.lower(),audio.suffix[1:].lower())
            args += ["-protocol_whitelist", "file", "-f", fmt, "-i", str(audio)]
        else:
            args += ["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
        args += ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", f"{len(frames)}:a:0",
                 "-map_metadata", "-1", "-map_chapters", "-1", "-t", str(total),
                 "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                 "-r","30","-profile:v","high","-level:v","4.0" if apple else "5.0",
                 "-b:v","11M","-minrate","11M","-maxrate","11M","-bufsize","11M",
                 "-x264-params","nal-hrd=cbr:force-cfr=1","-g","60","-af","apad",
                 "-c:a","aac","-b:a","256k","-ar","48000","-ac","2","-movflags","+faststart",str(movie)]
        run(args,tmp)
        report = probe(movie)
        vid, snd = report["streams"]
        bitrate = int(vid["bit_rate"])
        abr = int(snd["bit_rate"])
        duration = float(report["format"]["duration"])
        checks = {
            "h264": vid["codec_name"] == "h264" and vid["profile"] == "High" and (not apple or vid["level"] <= 40),
            "progressive": vid.get("field_order") == "progressive",
            "size": (vid["width"], vid["height"]) == (w,h),
            "fps": Fraction(vid["avg_frame_rate"]) == 30,
            "frames": int(vid["nb_frames"]) == sum(frames),
            "duration": abs(duration-total) < .04 and (not apple or 15 <= duration <= 30),
            "file_limit": not apple or movie.stat().st_size <= 500_000_000,
            "stereo_aac": snd["codec_name"] == "aac" and snd["channels"] == 2 and snd["sample_rate"] == "48000"
                           and abs(float(snd["duration"])-total) < .05,
            "video_rate_target": not apple or 10_000_000 <= bitrate <= 12_000_000
        }
        if not d.get("audio"):
            warnings.append("Silent stereo track. The original recording audio is intentionally discarded.")
        audio_target = 240000 <= abr <= 272000
        if apple and not audio_target:
            warnings.append("AAC measured outside 256 kbps ±16 kbps despite encoder target. Review before submission or supply a licensed stereo mix.")
        base = ["ffmpeg","-nostdin","-hide_banner","-v","error"]
        run(base + ["-ss", str(poster), "-i", str(movie), "-frames:v", "1", str(files/"poster.png")])
        picks = [0] + [round(sum(frames[:i])+n*.5) for i,n in enumerate(frames)] + [sum(frames)-1]
        pick = "+".join(f"eq(n,{x})" for x in picks)
        cols = min(4, len(picks))
        filters = ("blackdetect=d=0.35:pix_th=0.05,freezedetect=n=-50dB:d=2,"
                   f"select='{pick}',scale=320:-2,tile={cols}x{math.ceil(len(picks)/cols)}:padding=6:margin=6")
        log = run(["ffmpeg","-nostdin","-hide_banner","-v","info","-i",str(movie),
                   "-vf",filters,"-frames:v","1","-q:v","2",str(files/"inspection.jpg")]).stderr
        events = [line.split("]")[-1].strip() for line in log.splitlines()
                  if "black_start:" in line or "lavfi.freezedetect.freeze_start" in line]
        if events:
            warnings.append("Inspect black or still intervals. Re-capture stalled sequences.")
        qa = dict(platform=platform, device=device, locale=d["locale"], build=d["build"],
                  source_kind=kind, plan_sha256=digest(plan), clips=sources, file=movie.name,
                  sha256=digest(movie), dimensions=[w,h], seconds=duration, bytes=movie.stat().st_size,
                  poster_seconds=poster, fps=vid["avg_frame_rate"], video_bps=bitrate, audio_bps=abr,
                  audio_near_256k=audio_target, silent_track_requested=not bool(d.get("audio")),
                  audio_sha256=digest(audio) if d.get("audio") else None, checks=checks, warnings=warnings,
                  review_events=events, status="FAIL" if not all(checks.values()) else
                  ("DEMO_ONLY" if kind == "demo" else "MANUAL_REVIEW"))
        (files / "qa.json").write_text(json.dumps(qa, indent=2, ensure_ascii=False)+"\n",encoding="utf-8")
        files.rename(out)
    require(all(checks.values()), f"Encoding checks failed. Inspect {out / 'qa.json'}")
    return qa


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan", type=Path)
    ap.add_argument("outdir", type=Path)
    opts = ap.parse_args()
    try:
        print(json.dumps(render(opts.plan, opts.outdir), indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Video error: {exc}")
