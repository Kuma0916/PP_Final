#!/usr/bin/env python3
"""Check course-required document structure, length, builds and attribution state."""

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
COURSE = "https://nycu-sslab.github.io/PP-f26/project/"
PAPER_SECTIONS = [
    "Introduction",
    "Proposed Solution",
    "How Parallelization Is Done",
    "Experimental Methodology",
    "Experimental Results",
    "Related Work",
    "Contributions of Each Member",
    "Conclusions",
]
SLIDE_SECTIONS = [
    "Introduction and Motivation",
    "Problem Statement",
    "Changes since Proposal",
    "Proposed Solution",
    "How Parallelization Is Done",
    "Challenges Encountered",
    "Evaluation",
    "Related Work",
    "Contributions of Each Member",
    "Conclusion",
]


def tex_tree(path, main_directory, seen=None):
    seen = set() if seen is None else seen
    path = path.resolve()
    if path in seen:
        return ""
    seen.add(path)
    text = re.sub(r"(?<!\\)%[^\n]*", "", path.read_text())

    def expand(match):
        name = Path(match[1])
        if not name.suffix:
            name = name.with_suffix(".tex")
        for parent in [main_directory, path.parent]:
            target = (parent / name).resolve()
            if target.is_file():
                return tex_tree(target, main_directory, seen)
        raise FileNotFoundError(f"{path}: missing input {name}")

    return re.sub(r"\\input\{([^}]+)\}", expand, text)


def pdf_pages(path):
    out = subprocess.check_output(["pdfinfo", str(path)], text=True)
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M)[1])


def ordered_sections(source, expected):
    actual = re.findall(r"\\section(?:\[[^\]]*\])?\{([^}]+)\}", source)
    positions = [actual.index(name) for name in expected]
    assert positions == sorted(positions), (actual, expected)
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--submission",
        action="store_true",
        help="also require confirmed actual contributions",
    )
    args = parser.parse_args()
    paper = tex_tree(ROOT / "paper/final.tex", ROOT / "paper")
    slides = tex_tree(ROOT / "slides/presentation.tex", ROOT / "slides")
    assert re.search(r"\\documentclass\[[^]]*sigconf[^]]*9pt[^]]*\]\{acmart\}", paper)
    authors = re.findall(r"\\author\{([^}]+)\}", paper)
    assert len(authors) == 3
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", paper, re.S)[1]
    for name, value in re.findall(r"\\newcommand\{\\(\w+)\}\{([^{}]*)\}", paper):
        abstract = abstract.replace("\\" + name + "{}", value).replace(
            "\\" + name, value
        )
    words = len(re.sub(r"\\[A-Za-z]+|[{}]", " ", abstract).split())
    assert words <= 100, words
    paper_sections = ordered_sections(paper, PAPER_SECTIONS)
    slide_sections = ordered_sections(slides, SLIDE_SECTIONS)
    assert "\\title{" in slides and "\\titlepage" in slides
    pages = pdf_pages(ROOT / "paper/final.pdf")
    frames = len(re.findall(r"\\begin\{frame\}", slides))
    slide_pages = pdf_pages(ROOT / "slides/presentation.pdf")
    assert 4 <= pages <= 8, pages
    assert frames == slide_pages, (frames, slide_pages)
    for path in [ROOT / "paper/final.log", ROOT / "slides/presentation.log"]:
        log = path.read_text(errors="replace")
        assert (
            "There were undefined references" not in log
            and "There were undefined citations" not in log
        )
        assert "Overfull \\hbox" not in log, str(path)
    confirmed = (
        "\\TeamContributionsConfirmedtrue"
        in (ROOT / "paper/team_contributions.tex").read_text()
    )
    result = dict(
        course=COURSE,
        status="pass" if confirmed else "draft_pending_team_confirmation",
        paper_pages=pages,
        abstract_words=words,
        authors=authors,
        paper_sections=paper_sections,
        slide_pages=slide_pages,
        slide_sections=slide_sections,
        contributions_confirmed=confirmed,
        human_checks=[
            "Rehearse within 10 minutes; Q&A is 3 minutes.",
            "Explain diagrams in your own words; do not read a script.",
        ],
    )
    output = ROOT / "reproduction/documents-check.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f'DOCUMENTS_CHECK paper_pages={pages} abstract_words={words} slides={slide_pages} status={result["status"]}'
    )
    if args.submission and not confirmed:
        parser.exit(
            2,
            "Actual team contributions still require confirmation in paper/team_contributions.tex.\n",
        )


if __name__ == "__main__":
    main()
