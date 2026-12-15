"""Convert the works spreadsheet into data/works.json for the website.

Usage (from the music_data folder):

    python3 xls_parser.py
    cd .. && python3 build.py

Needs the xlrd package (pip install xlrd).
"""
import json
import re
from pathlib import Path

SPREADSHEET = 'Werkliste_2025_edited.xls'
OUTPUT = Path(__file__).resolve().parent.parent / 'data' / 'works.json'

DELIMITERS = "und", "+", ","
SPLIT_PATTERN = '|'.join(map(re.escape, DELIMITERS))

# Misspelled or inconsistent instrument names found in the spreadsheet's
# instrument column, mapped to the name used everywhere else. Every distinct
# name becomes an option in the website's filter, so a typo would otherwise
# show up as a separate "instrument". Add new entries here when the parser's
# instrument list shows one.
CORRECTIONS = {
    'Bontrabass': 'Kontrabass',
    'Klatinette': 'Klarinette',
    'Viloine': 'Violine',
    'Vioine': 'Violine',
    'Violone': 'Violine',   # used for violin parts ("Vl."), not the baroque violone
    'Pauke': 'Pauken',
    'Tuba': 'Basstuba',
    'Mandole': 'Mandola',
}


def normalize_instruments(names):
    """Strip, correct and de-duplicate instrument names, keeping their order."""
    result = []
    for name in names:
        name = name.strip()
        name = CORRECTIONS.get(name, name)
        if name and name not in result:
            result.append(name)
    return result


def parse_spreadsheet(path):
    import xlrd  # imported here so normalize_instruments can be used without xlrd

    sheet = xlrd.open_workbook(path).sheet_by_index(0)
    works = []
    for item in range(1, sheet.nrows):
        row = sheet.row(item)

        # Rows without an instruments column are year headings, not works.
        if row[3].ctype == xlrd.XL_CELL_EMPTY:
            continue

        date = row[2].value
        if isinstance(date, float) and date.is_integer():
            date = int(date)

        works.append({
            'name': row[0].value,
            'type': row[1].value,
            'date': date,
            'instruments_text': row[3].value,
            'instruments': normalize_instruments(re.split(SPLIT_PATTERN, row[4].value)),
        })
    return works


def write_works(works):
    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, 'w', encoding='utf-8', newline='\n') as outfile:
        json.dump(works, outfile, ensure_ascii=False, indent=2)
        outfile.write('\n')


def main():
    works = parse_spreadsheet(SPREADSHEET)
    write_works(works)

    instruments = sorted({i for w in works for i in w['instruments']}, key=str.casefold)
    print(f'{len(works)} works written to {OUTPUT}')
    print('Instruments (check for typos, they become filter options):')
    for instrument in instruments:
        print('  ' + instrument)


if __name__ == '__main__':
    main()
