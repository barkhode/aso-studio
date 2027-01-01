"""Rebuild the distributable from the launcher and readable sources, or check for drift."""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "ASO-Studio.py"
GROUPS = ("scripts/*.py", "assets/*.json", "references/*.md")
EXAMPLE = ("track.b64", "timer.html", "mark.html", "cuts.json", "batch.json", "rehearse.py", "listing.json")


def literal(content: str) -> str:
    for delimiter in ("'''", '"""'):
        if delimiter not in content and not content.endswith((delimiter[0], "\\")):
            return "r" + delimiter + content + delimiter
    return "(\n" + "".join(repr(line) + "\n" for line in content.splitlines(True)) + ")"


def bundle() -> str:
    source = (ROOT / "tools/launcher.py").read_text(encoding="utf-8")
    for group in GROUPS:
        for file in sorted(ROOT.glob(group)):
            key = file.relative_to(ROOT).as_posix()
            body = literal(file.read_text(encoding="utf-8"))
            source += f"\n# -------- {file.name} --------\nMODULES[{key!r}]={body}\n"
    source += "\n# Demo sources. These are used only by the optional demo command.\nEXAMPLE={}\n"
    for name in EXAMPLE:
        content = (ROOT / "examples/repdeck" / name).read_text(encoding="utf-8")
        # The v1 demo embeds the listing without the editor's final newline.
        if name == "listing.json":
            content = content.removesuffix("\n")
        body = literal(content)
        source += f"EXAMPLE[{name!r}]={body}\n"
    source += '\nif __name__=="__main__":\n    try:sys.exit(main())\n    except (ValueError,OSError) as e:sys.exit(str(e))\n'
    compile(source, str(TARGET), "exec")
    return source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Exit nonzero if the release copy is stale.")
    args = parser.parse_args()
    result = bundle().encode("utf-8")
    if args.check:
        if not TARGET.exists() or result != TARGET.read_bytes():
            raise SystemExit("Distribution differs. Run python3 tools/bundle.py and review the changes.")
        print("Distribution matches all included sources.")
    else:
        TARGET.write_bytes(result)
        print(f"Built {TARGET.name} ({len(result):,} bytes)")
