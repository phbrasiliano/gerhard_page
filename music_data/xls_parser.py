"""Convert the works spreadsheet into data/works.json for the website.

Usage (from the music_data folder):

    python3 xls_parser.py
    cd .. && python3 build.py

Needs the xlrd package (pip install xlrd).
"""
import json
import re
from pathlib import Path

import xlrd

SPREADSHEET = 'Werkliste_2025_edited.xls'
OUTPUT = Path(__file__).resolve().parent.parent / 'data' / 'works.json'

sheet = xlrd.open_workbook(SPREADSHEET).sheet_by_index(0)

delimiters = "und", "+", ","
regex_pattern = '|'.join(map(re.escape, delimiters))

works = []
instrument_set = set()

for item in range(1, sheet.nrows):
    active_row = sheet.row(item)

    # Rows without an instruments column are year headings, not works.
    if active_row[3].ctype == xlrd.XL_CELL_EMPTY:
        continue

    date = active_row[2].value
    if isinstance(date, float) and date.is_integer():
        date = int(date)

    instruments = [i.strip() for i in re.split(regex_pattern, active_row[4].value)]
    instruments = [i for i in instruments if i]

    works.append({
        'name': active_row[0].value,
        'type': active_row[1].value,
        'date': date,
        'instruments_text': active_row[3].value,
        'instruments': instruments,
    })
    instrument_set.update(instruments)

OUTPUT.parent.mkdir(exist_ok=True)
with open(OUTPUT, 'w', encoding='utf-8', newline='\n') as outfile:
    json.dump(works, outfile, ensure_ascii=False, indent=2)
    outfile.write('\n')

print(f'{len(works)} works written to {OUTPUT}')
print('Instruments (check for typos, they become filter options):')
for instrument in sorted(instrument_set, key=str.casefold):
    print('  ' + instrument)
