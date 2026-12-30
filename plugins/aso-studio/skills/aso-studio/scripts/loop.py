#!/usr/bin/env python3
"""Build silent Apple header/search loops, separate from device app previews."""
import argparse
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

if __package__:
    from .video import digest, probe, require, run
else:
    from video import digest, probe, require, run


def png_size(src):
    # Inspect chunk types, never a coincidental byte sequence in compressed pixels.
    with src.open("rb") as f:
        head = f.read(26)
        require(head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR" and
                head[25:26] == b"\x02", "Use a flattened, opaque RGB PNG")
        f.seek(8)
        while True:
            chunk = f.read(8)
            require(len(chunk)==8, "Truncated PNG")
            require(chunk[4:] not in (b"tRNS",b"acTL"), "Use a static PNG without transparency")
            if chunk[4:] == b"IDAT":
                break
            f.seek(int.from_bytes(chunk[:4],"big")+4,1)
    return tuple(int.from_bytes(head[k:k+4],"big") for k in (16,20))


def loop(placement, source, outdir, seconds=None, fps=None):
    src, out = Path(source).resolve(), Path(outdir).absolute()
    require(src.is_file() and not out.exists(), "Supply a local file and new output directory")
    still = src.suffix.lower() == ".png"
    require(placement in ("header","search"), "Choose header or search")
    if still:
        w, h = png_size(src)
        seconds = 8 if seconds is None else seconds
        fps = 30 if fps is None else fps
        require(fps in (30,60) and 5 <= seconds <= 30, "Use 30 or 60 fps and 5–30 seconds")
        frames = round(seconds * fps)
    else:
        require(src.suffix.lower() in {".mp4",".m4v",".mov"} and fps is None and seconds is None,
                "Supply final MOV, M4V or MP4 footage without length/rate flags")
        v = next((s for s in probe(src)["streams"] if s["codec_type"]=="video"
                  and not s["disposition"]["attached_pic"]), None)
        require(v and not any(x.get("rotation") for x in v.get("side_data_list", [])),
                "Provide an upright, finalized video track")
        require(v.get("color_transfer") not in ("smpte2084","arib-std-b67"), "Supply SDR footage")
        w, h = v["width"], v["height"]
        rate = Fraction(v["avg_frame_rate"])
        require(rate in (30,60) and rate == Fraction(v["r_frame_rate"]), "Use constant 30 or 60 fps")
        fps, frames = int(rate), int(v["nb_frames"])
        require(5 <= frames/fps <= 30, "Use 5–30 seconds of finished, seamless footage")
    if placement == "header":
        require((w,h)==(3840,1646), "Product page header requires 3840×1646")
        safe = [1097,493,1646,661]
    else:
        require(w*2==h*3 and 1920 <= w <= 3840 and w%2==h%2==0,
                "Use an even-dimension 3:2 search results asset between 1920×1280 and 3840×2560")
        safe = [round(x*w/3840) for x in (836,765,2168,1030)]
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as wd:
        dest = Path(wd)/"deliver"
        dest.mkdir()
        movie = dest/f"{placement}.mp4"
        cmd = ["ffmpeg","-nostdin","-v","error","-filter_complex_threads","3",
               "-protocol_whitelist","file"]
        if still:
            # Animate only the outer atmosphere. Keep the central 60% visually stationary.
            phase = f"2*PI*(N/{frames}+0.58*X/W+0.34*Y/H)"
            graph = (
                f"[0:v]format=yuv420p,loop=loop=-1:size=1:start=0,setpts=N/({fps}*TB)[art];"
                f"color=black:s=192x104:r={fps},format=yuva420p,"
                f"geq=lum='126+104*cos({phase})':cb=126:cr=130:"
                "a='14*(1-cos(PI*clip((abs(X/W-0.5)-0.30)*6,0,1)))',"
                f"scale={w}:{h}:flags=bilinear[light];"
                "[art][light]overlay,setsar=1[m]")
            cmd += ["-framerate",str(fps),"-f","png_pipe","-i",str(src),"-filter_complex",graph,"-map","[m]"]
        else:
            cmd += ["-f","mov","-i",str(src),"-map",f"0:{v['index']}","-vf","setsar=1"]
        cmd += ["-map_metadata","-1","-map_chapters","-1","-an","-r",str(fps),"-frames:v",str(frames),
                "-pix_fmt","yuv420p","-c:v","libx264","-threads","5","-preset","veryfast",
                "-crf","16","-movflags","+faststart",str(movie)]
        run(cmd)
        meta = probe(movie)
        video = meta["streams"][0]
        require(len(meta["streams"])==1 and video["codec_name"]=="h264" and
                (video["width"],video["height"])==(w,h) and int(video["nb_frames"])==frames and
                Fraction(video["avg_frame_rate"])==fps and 5 <= float(meta["format"]["duration"]) <= 30,
                "Failed encoding checks. Review the source.")
        base = ["ffmpeg","-nostdin","-v","error","-i",str(movie)]
        run(base+["-frames:v","1",str(dest/"poster.png")])
        indices = [0,1,frames//2,frames-2,frames-1]
        expr = "+".join(f"eq(n,{i})" for i in indices)
        filt = f"select='{expr}',scale=192:120,format=gray"
        buf = subprocess.run(base+["-vf",filt,"-fps_mode","passthrough","-f","rawvideo","-"],
                             capture_output=True,check=True,timeout=600).stdout
        area = 192*120
        require(len(buf)==5*area,"Unable to inspect seam frames")
        def delta(i,j):
            return round(sum(abs(a-b) for a,b in zip(buf[i*area:(i+1)*area],buf[j*area:(j+1)*area]))/area,3)
        seam, ordinary = delta(0,4), (delta(0,1)+delta(3,4))/2
        flags = []
        if seam > max(2.5, ordinary*2):
            flags.append("Possible visible seam. Inspect the last to first frame transition and revise the cut.")
        if still and delta(0,2)<.25:
            flags.append("Minimal visible motion. Consider a still instead.")
        qa = dict(placement=placement, source_sha256=digest(src), file=movie.name, sha256=digest(movie),
                  seconds=frames/fps, fps=fps, frames=frames, dimensions=[w,h], audio=False,
                  safe_xywh=safe, mode="peripheral_light" if still else "finished_footage",
                  seam_luma_delta=seam, neighboring_luma_delta=ordinary, mid_luma_delta=delta(0,2),
                  status="REVIEW_SEAM" if flags else "MANUAL_REVIEW", warnings=flags)
        (dest/"qa.json").write_text(json.dumps(qa,indent=2)+"\n",encoding="utf-8")
        dest.rename(out)
    return qa


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("placement",choices=["header","search"])
    ap.add_argument("source")
    ap.add_argument("outdir")
    ap.add_argument("--seconds",type=float)
    ap.add_argument("--fps",type=int,choices=[30,60])
    try:
        print(json.dumps(loop(**vars(ap.parse_args())),indent=2))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Loop error: {exc}")
