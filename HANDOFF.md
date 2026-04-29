# FET Converter — handoff

## What this tool does
Takes a FET-exported HTML timetable (per-teacher tables, one per teacher,
with the teacher's initials in `<caption><span class="name">XYZ</span></caption>`)
and replaces each lesson cell's subject *code* with the human-readable subject
*name*, looked up by `(teacher, code)` from a CSV.

Each cell looks like:

    <td>EJE, LBO, SDA, XAX<br />6<br />ArtsRotation<br /></td>
                                     ^^^^^^^^^^^^^
                                     this is the code that gets replaced

The "teacher" used for the lookup is the table-owner (from the caption),
NOT any of the teachers listed inside the cell. So `ArtsRotation` becomes
"Visual Arts" in SDA's table, "Drama" in LBO's table, "Music" in EJE's table.

## Files
- `convert_fet.py` — the script. Pure stdlib (no `pip install` needed).
- `FET Convertor - Sheet1.csv` — the mapping. No header. Three columns:
  `teacher_initials, subject_code, subject_name`.
- `halcyon6_teachers_days_horizontal.html` — the FET export. Overwritten in place.

## Usage
    python3 convert_fet.py <html_file> <csv_file>

Example:
    python3 convert_fet.py halcyon6_teachers_days_horizontal.html "FET Convertor - Sheet1.csv"

The script prints how many cells were replaced, and to stderr lists every
`(teacher, code)` pair that had no CSV mapping (left untouched).

## Important: re-running
The script overwrites the HTML in place. After a successful run the codes
have been replaced with names, so re-running on the *same* HTML will find
nothing to replace. The expected workflow is:

1. Re-export a fresh HTML from FET (overwriting the converted one).
2. Update the CSV if mappings changed.
3. Run the script.

## Known unmapped codes (as of last run)
These pairs appeared in the HTML but have no CSV row, so were left alone.
Decide for each whether to add a CSV entry or to leave it as-is:

    ABL  Explorations          LCO  10English
    ALI  M1                    LCO  Explorations
    ALI  M2                    LDE  Explorations
    CGA  PHE                   MLI  Languages
    EMI  10PSHEE               MST  M1
    EPP  Languages             MST  M2
    FEL  Explorations          NHA  10PSHEE
    GAF  Explorations          NHA  Explorations
    JCR  Explorations          OBY  10Lang
    JCR  PHE                   PDE  Languages
    JRO  Explorations          RMK  Explorations
    KJE  LG1                   RMK  Mathematics
    KJE  M1                    RSM  LG1
    KJE  M2                    RSM  M1
    KWT  Mathematics           RSM  M2
    LBO  Explorations          SDA  Explorations
                               SLO  LG1
                               SLO  M2
                               SST  10English
                               TBU  Explorations
                               XAX  ArtsRotation

## Internals (so you can extend)
- Tables are matched with `<table\b[^>]*>.*?</table>` (regex, DOTALL).
- Inside each table, the caption's `<span class="name">` gives the teacher.
- Cells are matched with a regex that requires exactly three
  `<br />`-separated chunks before `</td>`; cells like `<td>-x-</td>`,
  `<td>---</td>`, or empty cells are ignored.
- Replacement preserves the `<td ...>` open tag (including any `rowspan`),
  the teachers list, the students list, and the trailing `</td>`. Only the
  third chunk (the code) is rewritten.

## Likely next changes
- Add the unmapped codes above to the CSV.
- If FET ever changes the cell format (e.g. a 4th `<br />` line for room
  number), the cell regex needs updating — search for `CELL_RE`.
- If you want a dry-run / preview mode, add an `--dry-run` flag that
  skips the `write_text` call and just prints the diff summary.
