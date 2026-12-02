# add_motec_time_column.py

Script per post-processare un CSV del logger PCARS2 e creare un nuovo CSV compatibile con MotecLogGenerator, aggiungendo la colonna `time` come prima colonna.

## Cosa fa

- Se trova `time_s`, usa quella per costruire `time`
- Se `time_s` non c'è ma trova `timestamp_iso`, calcola i secondi trascorsi rispetto alla prima riga
- Salva un nuovo file con suffisso `_motec.csv`

## Uso base

```bat
py add_motec_time_column.py "C:\Users\lemon\Documents\pcars2_logger\logs\sessione_test_2_20261021_003922.csv"
```

## Scegliere la sorgente del tempo

```bat
py add_motec_time_column.py "file.csv" --source time_s
py add_motec_time_column.py "file.csv" --source timestamp_iso
```

## Output personalizzato

```bat
py add_motec_time_column.py "file.csv" -o "file_motec.csv"
```

## Opzione utile per MotecLogGenerator

Per togliere alcune colonne testuali che possono dare fastidio al converter:

```bat
py add_motec_time_column.py "file.csv" --drop-non-numeric-text
```
