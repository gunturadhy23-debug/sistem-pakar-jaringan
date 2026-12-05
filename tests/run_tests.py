"""Menjalankan skenario uji dan mencetak tabel Markdown untuk README.

    python -m tests.run_tests            # ringkasan + exit code 1 jika ada yang gagal
    python -m tests.run_tests --markdown # tabel siap tempel ke README
"""
import json
import sys
from pathlib import Path

from engine.inference_engine import InferenceEngine
from knowledge_base.loader import load_knowledge_base

CASES_PATH = Path(__file__).with_name("test_cases.json")


def run():
    engine = InferenceEngine(load_knowledge_base())
    rows = []
    for case in json.loads(CASES_PATH.read_text(encoding="utf-8")):
        result = engine.diagnose(case["facts"])
        top = result["diagnoses"][0] if result["diagnoses"] else None
        actual = top["id"] if top else None
        rows.append({
            "id": case["id"], "name": case["name"],
            "input": ", ".join(f"{k}={v:g}" for k, v in case["facts"].items()) or "(kosong)",
            "expected": case["expected"] or "tidak ada diagnosis",
            "actual": f"{top['id']} ({top['percent']}%)" if top else "tidak ada diagnosis",
            "ok": actual == case["expected"],
        })
    return rows


def main():
    rows = run()
    if "--markdown" in sys.argv:
        print("| ID | Skenario | Input (gejala=CF) | Diharapkan | Keluaran aplikasi | Status |")
        print("|----|----------|-------------------|------------|-------------------|--------|")
        for r in rows:
            status = "Sesuai" if r["ok"] else "Tidak sesuai"
            print(f"| {r['id']} | {r['name']} | `{r['input']}` | {r['expected']} | {r['actual']} | {status} |")
    else:
        for r in rows:
            print(f"{'PASS' if r['ok'] else 'FAIL'}  {r['id']}  {r['name']}  ->  {r['actual']}")
    failed = [r for r in rows if not r["ok"]]
    print(f"\n{len(rows) - len(failed)}/{len(rows)} skenario sesuai.", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
