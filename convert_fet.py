#!/usr/bin/env python3
"""Apply CSV-driven subject-name substitutions to a FET-exported HTML timetable.

For each per-teacher table in the HTML, replace the subject code (the third
<br />-separated chunk in every cell) with the human-readable subject name from
the CSV, when the (teacher, code) pair has a mapping. The HTML is overwritten
in place.

CSV columns (no header): teacher_initials, subject_code, subject_name
Usage: python3 convert_fet.py <html> <csv>
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path


CAPTION_RE = re.compile(
    r'<caption[^>]*>.*?<span class="name">([^<]+)</span>.*?</caption>',
    re.DOTALL,
)
TABLE_RE = re.compile(r"<table\b[^>]*>.*?</table>", re.DOTALL)
CELL_RE = re.compile(
    r"(<td\b[^>]*>)([^<]*)<br\s*/?>([^<]*)<br\s*/?>([^<]*)<br\s*/?>(\s*</td>)",
    re.DOTALL,
)


def load_mapping(csv_path: Path) -> dict[tuple[str, str], str]:
    mapping: dict[tuple[str, str], str] = {}
    with csv_path.open(newline="", encoding="utf-8") as f:
        for row_num, row in enumerate(csv.reader(f), start=1):
            if not row or all(not c.strip() for c in row):
                continue
            if len(row) < 3:
                print(f"warning: csv row {row_num} has <3 columns: {row!r}", file=sys.stderr)
                continue
            teacher, code, name = row[0].strip(), row[1].strip(), row[2].strip()
            key = (teacher, code)
            if key in mapping and mapping[key] != name:
                print(
                    f"warning: csv duplicate ({teacher}, {code}): "
                    f"{mapping[key]!r} vs {name!r} — keeping last",
                    file=sys.stderr,
                )
            mapping[key] = name
    return mapping


def convert_table(table_html: str, mapping: dict[tuple[str, str], str], stats: dict) -> str:
    cap = CAPTION_RE.search(table_html)
    if not cap:
        return table_html
    teacher = cap.group(1).strip()

    def repl(m: re.Match[str]) -> str:
        open_td, teachers_chunk, students_chunk, code_chunk, close_td = m.groups()
        code = code_chunk.strip()
        if not code:
            return m.group(0)
        new = mapping.get((teacher, code))
        if new is None:
            stats["unmatched"].add((teacher, code))
            return m.group(0)
        stats["replaced"] += 1
        return f"{open_td}{teachers_chunk}<br />{students_chunk}<br />{new}<br />{close_td}"

    return CELL_RE.sub(repl, table_html)


def convert(html: str, mapping: dict[tuple[str, str], str]) -> tuple[str, dict]:
    stats = {"replaced": 0, "unmatched": set()}
    out = TABLE_RE.sub(lambda m: convert_table(m.group(0), mapping, stats), html)
    return out, stats


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("html", type=Path)
    p.add_argument("csv", type=Path)
    args = p.parse_args()

    mapping = load_mapping(args.csv)
    html = args.html.read_text(encoding="utf-8")
    out, stats = convert(html, mapping)
    args.html.write_text(out, encoding="utf-8")

    print(f"replaced {stats['replaced']} cell(s) in {args.html}")
    if stats["unmatched"]:
        print(
            f"{len(stats['unmatched'])} (teacher, code) pair(s) had no CSV mapping:",
            file=sys.stderr,
        )
        for teacher, code in sorted(stats["unmatched"]):
            print(f"  {teacher}  {code}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
