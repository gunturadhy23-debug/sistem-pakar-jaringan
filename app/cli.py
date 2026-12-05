"""Antarmuka baris perintah: tanya gejala satu per satu lalu tampilkan diagnosis."""
from engine.explanation import format_text


def _ask(symptom, levels):
    """Minta satu jawaban 0..4. Enter = 0. Ulangi jika input tidak valid."""
    while True:
        raw = input("  Jawaban [0-4, Enter=0, q=selesai]: ").strip().lower()
        if raw == "q":
            return None
        if raw == "":
            return 0.0
        if raw.isdigit() and int(raw) < len(levels):
            return levels[int(raw)]["value"]
        print(f"  Pilihan tidak valid. Ketik angka 0 sampai {len(levels) - 1}.")


def run_cli(engine):
    kb = engine.kb
    print(f"\n{kb.meta['title']}\nMetode: {kb.meta['method']}\n")
    print("Seberapa yakin Anda dengan tiap gejala?")
    for i, level in enumerate(kb.cf_levels):
        print(f"  {i} = {level['label']}")

    facts, finished = {}, False
    try:
        for category in kb.categories:
            if finished:
                break
            print(f"\n== {category['title']} ==")
            for symptom in kb.symptoms.values():
                if symptom["category"] != category["id"]:
                    continue
                print(f"\n[{symptom['id']}] {symptom['text']}\n  ({symptom['hint']})")
                value = _ask(symptom, kb.cf_levels)
                if value is None:
                    finished = True
                    break
                facts[symptom["id"]] = value
    except (EOFError, KeyboardInterrupt):
        print("\nInput dihentikan, diagnosis dihitung dari jawaban yang sudah ada.")

    print("\n" + "=" * 60 + "\nHASIL DIAGNOSIS\n" + "=" * 60)
    print(format_text(engine.diagnose(facts)))
