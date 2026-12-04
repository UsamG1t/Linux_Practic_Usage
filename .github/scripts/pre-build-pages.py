#!/usr/bin/env python3
"""Stage the Markdown and attachments for a Zensical build."""

import argparse
import re
import shutil
import subprocess
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[2]
CONFIG = REPOSITORY / ".github" / "pages"
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
DISPLAY_MATH = re.compile(r"( {0,3})\$\$.+\$\$[ \t]*")
ORDERED_ITEM = re.compile(r"\d+\.[ \t]")
HEADING = re.compile(r"^(#{1,6})[ \t]+")


def prepare_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    prepared = []
    headings = []
    fence = ""
    for index, line in enumerate(lines):
        marker = FENCE.match(line)
        if marker:
            delimiter, suffix = marker.groups()
            if not fence:
                fence = delimiter
            elif delimiter.startswith(fence) and not suffix.strip():
                fence = ""
        elif not fence:
            if line.rstrip() == "[:contents:]":
                continue

            if heading := HEADING.match(line):
                headings.append((len(prepared), len(heading[1])))

            formula = DISPLAY_MATH.fullmatch(line)
            if formula:
                previous = next((item for item in reversed(prepared) if item.strip()), "")
                # Python Markdown requires four spaces for a continuation in a list.
                if len(formula[1]) == 3 and ORDERED_ITEM.match(previous):
                    line = " " + line
                if prepared and prepared[-1].strip():
                    prepared.append("")
                if index + 1 < len(lines) and lines[index + 1].strip():
                    line += "\n"
        prepared.append(line)

    # Zensical uses the first H1 as a page title. Treat multiple H1s as sections.
    if sum(level == 1 for _, level in headings) > 1:
        for index, level in headings:
            if level < 6:
                prepared[index] = "#" + prepared[index]

    return "\n".join(prepared) + ("\n" if markdown.endswith("\n") else "")


def stage_site(project: Path, pilot: bool) -> None:
    docs = project / "docs"
    docs.mkdir(parents=True)
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPOSITORY)
    for name in tracked.decode("utf-8").split("\0"):
        path = Path(name)
        if not name or name == "_config.yml" or any(p.startswith(".") for p in path.parts):
            continue
        if pilot and path.parts[0] != "Terminal-Shell":
            continue
        source = REPOSITORY / path
        target = docs / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() == ".md":
            target.write_text(prepare_markdown(source.read_text(encoding="utf-8")), encoding="utf-8")
        else:
            shutil.copy2(source, target)

    if pilot:
        (docs / "index.md").write_text(
            "# Terminal-Shell\n\n[Работа в командной строке](Terminal-Shell/README.md)\n",
            encoding="utf-8",
        )

    scripts = docs / "javascripts"
    scripts.mkdir(exist_ok=True)
    shutil.copy2(CONFIG / "mathjax.js", scripts / "linux-practic-mathjax.js")
    shutil.copy2(CONFIG / "zensical.toml", project / "zensical.toml")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="temporary Zensical project directory")
    parser.add_argument("--pilot", action="store_true", help="build only Terminal-Shell")
    args = parser.parse_args()
    stage_site(args.project, args.pilot)


if __name__ == "__main__":
    main()
