import argparse
import csv
from datetime import datetime
from pathlib import Path


def parse_iso_utc(value: str) -> datetime:
    value = value.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    return datetime.fromisoformat(value)


def build_time_values(rows, mode):
    if mode == 'time_s':
        values = []
        for i, row in enumerate(rows, start=2):
            raw = (row.get('time_s') or '').strip()
            if raw == '':
                raise ValueError(f"Riga {i}: colonna 'time_s' vuota")
            values.append(raw)
        return values

    if mode == 'timestamp_iso':
        timestamps = []
        for i, row in enumerate(rows, start=2):
            raw = (row.get('timestamp_iso') or '').strip()
            if raw == '':
                raise ValueError(f"Riga {i}: colonna 'timestamp_iso' vuota")
            timestamps.append(parse_iso_utc(raw))
        t0 = timestamps[0]
        return [f"{(t - t0).total_seconds():.6f}" for t in timestamps]

    raise ValueError(f"Modo non supportato: {mode}")


def main():
    parser = argparse.ArgumentParser(description='Aggiunge una colonna time in testa a un CSV del logger PCARS2 per MotecLogGenerator')
    parser.add_argument('input_csv', help='CSV sorgente')
    parser.add_argument('-o', '--output', help='CSV di output; default = input con suffisso _motec.csv')
    parser.add_argument('--source', choices=['auto', 'time_s', 'timestamp_iso'], default='auto', help='Colonna da usare per costruire time')
    parser.add_argument('--drop-non-numeric-text', action='store_true', help='Rimuove alcune colonne testuali note (utile per converter MoTeC)')
    args = parser.parse_args()

    input_path = Path(args.input_csv)
    if not input_path.exists():
        raise FileNotFoundError(f"File non trovato: {input_path}")

    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_name(input_path.stem + '_motec.csv')

    with input_path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    if not fieldnames:
        raise ValueError('CSV senza intestazioni')
    if not rows:
        raise ValueError('CSV vuoto (nessuna riga dati)')

    source = args.source
    if source == 'auto':
        if 'time_s' in fieldnames:
            source = 'time_s'
        elif 'timestamp_iso' in fieldnames:
            source = 'timestamp_iso'
        else:
            raise ValueError("Impossibile creare la colonna time: manca sia 'time_s' sia 'timestamp_iso'")

    time_values = build_time_values(rows, source)

    columns_to_skip = set()
    if args.drop_non_numeric_text:
        for name in ['timestamp_iso', 'mTrackLocation', 'mTrackVariation']:
            if name in fieldnames:
                columns_to_skip.add(name)

    remaining_fields = [f for f in fieldnames if f not in columns_to_skip and f != 'time']
    out_fields = ['time'] + remaining_fields

    with output_path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=out_fields)
        writer.writeheader()
        for row, t in zip(rows, time_values):
            out_row = {'time': t}
            for field in remaining_fields:
                out_row[field] = row.get(field, '')
            writer.writerow(out_row)

    print(f"Creato file: {output_path}")
    print(f"Sorgente tempo usata: {source}")
    print('Prima colonna scritta: time')


if __name__ == '__main__':
    main()
