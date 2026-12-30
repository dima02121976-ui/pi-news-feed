"""Report potential spreadsheet formulas without displaying cell contents."""
import argparse
import csv
import json
import re

SEPARATORS = dict(comma=',', semicolon=';', tab='\t', pipe='|')
PREFIX = re.compile(r'^[\s\ufeff\u200b-\u200f\x00-\x1f]*([=+@\-＝＋＠－])')


def scan(path, delimiter):
    hits = []
    count = rows = 0
    with open(path, encoding='utf-8-sig', newline='') as stream:
        for rows, row in enumerate(csv.reader(stream, delimiter=delimiter,
                                               strict=True), 1):
            for column, cell in enumerate(row, 1):
                if '\x00' in cell:
                    raise ValueError('NUL')
                match = PREFIX.match(cell)
                if match:
                    count += 1
                    if len(hits) < 100:
                        hits.append(dict(record=rows, column=column,
                                         marker=match.group(1)))
    return dict(records=rows, risks=count, first_100=hits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file')
    parser.add_argument('-d', '--delimiter', choices=SEPARATORS, default='comma')
    args = parser.parse_args()
    try:
        result = scan(args.file, SEPARATORS[args.delimiter])
    except (OSError, ValueError, csv.Error):
        parser.error('Cannot read CSV. Check path, UTF-8, quotes and field size.')
    print(json.dumps(result, indent=2))
    return int(result['risks'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
