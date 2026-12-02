#!/usr/bin/env python3
"""
Patch per MotecLogGenerator (stevendaniluk/MotecLogGenerator).

Aggiunge la generazione automatica di un file .ldx con lap beacon
a partire da una colonna CSV chiamata lap_trigger.

Uso dopo aver installato MotecLogGenerator:

python motec_log_generator_lap_beacon_patch.py /percorso/di/MotecLogGenerator

Lo script:
- fa backup di motec_log_generator.py
- inserisce la funzione write_ldx_beacons()
- modifica la chiamata finale per scrivere anche il file .ldx

Il file .ldx usa Marker Time in microsecondi.
"""

import shutil
import sys
from pathlib import Path


PATCH_FUNCTION = r'''

def write_ldx_beacons(ld_filename, data_log, lap_trigger_channel="lap_trigger"):
    """Scrive un file .ldx con lap beacon a partire dal canale lap_trigger.

    Il file .ldx usa Marker Time in microsecondi.
    MoTeC calcola i lap come intervalli tra marker consecutivi.
    """
    from pathlib import Path
    from xml.etree.ElementTree import Element, SubElement, ElementTree

    ldx_filename = str(Path(ld_filename).with_suffix(".ldx"))

    root = Element("LDXFile")
    layers = SubElement(root, "Layers")
    layer = SubElement(layers, "Layer")
    marker_block = SubElement(layer, "MarkerBlock")
    marker_group = SubElement(marker_block, "MarkerGroup")

    channel = data_log.channels.get(lap_trigger_channel)
    if channel is None:
        SubElement(marker_group, "Marker", {"Time": "0"})
    else:
        values = channel.values
        sample_rate = data_log.frequency
        for index, value in enumerate(values):
            try:
                is_beacon = int(value) == 1
            except (TypeError, ValueError):
                is_beacon = False

            if not is_beacon:
                continue

            time_us = int(round(index / sample_rate * 1_000_000))
            SubElement(marker_group, "Marker", {"Time": str(time_us)})

        if len(marker_group) == 0:
            SubElement(marker_group, "Marker", {"Time": "0"})

    ElementTree(root).write(ldx_filename, encoding="utf-8", xml_declaration=True)
    print("Saved MoTeC lap beacon file: %s" % ldx_filename)
    return ldx_filename

'''


OLD_WRITE = """    motec_log.write(ld_filename)
    print("Done!")"""

NEW_WRITE = """    motec_log.write(ld_filename)
    write_ldx_beacons(ld_filename, data_log, lap_trigger_channel="lap_trigger")
    print("Done!")"""


def patch_file(repo_dir):
    repo = Path(repo_dir).expanduser().resolve()
    script = repo / "motec_log_generator.py"

    if not script.exists():
        print(f"ERROR: file non trovato: {script}")
        return 1

    backup = script.with_suffix(".py.bak_before_lap_beacon")
    if not backup.exists():
        shutil.copy2(script, backup)
        print(f"Backup creato: {backup}")

    text = script.read_text(encoding="utf-8")

    if "def write_ldx_beacons" in text:
        print("La patch sembra già applicata.")
        return 0

    if OLD_WRITE not in text:
        print("ERROR: non ho trovato il punto di scrittura del file .ld.")
        print("Verifica che stai usando la versione originale di MotecLogGenerator.")
        return 1

    text = text.replace(OLD_WRITE, NEW_WRITE)

    marker = 'if __name__ == ' + chr(39) + '__main__' + chr(39) + ':'
    if marker not in text:
        print("ERROR: non ho trovato il blocco if __name__ == __main__.")
        return 1

    text = text.replace(marker, PATCH_FUNCTION + "\n" + marker)
    script.write_text(text, encoding="utf-8")

    print("Patch applicata correttamente.")
    print("Ora MotecLogGenerator generera anche un file .ldx con i lap beacon.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python motec_log_generator_lap_beacon_patch.py /percorso/di/MotecLogGenerator")
        sys.exit(1)

    sys.exit(patch_file(sys.argv[1]))

