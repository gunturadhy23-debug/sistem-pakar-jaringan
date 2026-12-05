"""Memuat dan memvalidasi basis pengetahuan (rules.json).

Validasi dijalankan saat load supaya basis pengetahuan yang tidak konsisten
(ID ganda, referensi gejala/diagnosis yang tidak ada, CF di luar rentang,
aturan duplikat) langsung ketahuan sebelum mesin inferensi dipakai.
"""
import json
from dataclasses import dataclass
from pathlib import Path

KB_PATH = Path(__file__).with_name("rules.json")


class KnowledgeBaseError(Exception):
    """Dilempar jika basis pengetahuan tidak valid. Pesannya memuat semua masalah."""


@dataclass(frozen=True)
class Rule:
    id: str
    premises: tuple  # ID gejala yang harus terpenuhi semua (AND)
    conclusion: str  # ID diagnosis
    cf: float        # CF pakar, 0 < cf <= 1


@dataclass
class KnowledgeBase:
    meta: dict
    categories: list
    cf_levels: list
    exclusive_pairs: list
    symptoms: dict   # id -> {id, category, text, hint}
    diagnoses: dict  # id -> {id, name, description, solutions}
    rules: list


def validate(raw: dict) -> list:
    """Kembalikan daftar pesan masalah. Daftar kosong berarti basis pengetahuan valid."""
    problems = []
    symptom_ids = [s["id"] for s in raw["symptoms"]]
    diagnosis_ids = [d["id"] for d in raw["diagnoses"]]
    category_ids = {c["id"] for c in raw["categories"]}

    for label, ids in (("gejala", symptom_ids), ("diagnosis", diagnosis_ids),
                       ("aturan", [r["id"] for r in raw["rules"]])):
        duplicates = {i for i in ids if ids.count(i) > 1}
        if duplicates:
            problems.append(f"ID {label} ganda: {sorted(duplicates)}")

    for s in raw["symptoms"]:
        if s["category"] not in category_ids:
            problems.append(f"Gejala {s['id']} memakai kategori tidak dikenal: {s['category']}")

    seen_signatures = {}
    for r in raw["rules"]:
        if not r["if"]:
            problems.append(f"Aturan {r['id']} tidak punya premis")
        for p in r["if"]:
            if p not in symptom_ids:
                problems.append(f"Aturan {r['id']} memakai gejala tidak dikenal: {p}")
        if r["then"] not in diagnosis_ids:
            problems.append(f"Aturan {r['id']} menyimpulkan diagnosis tidak dikenal: {r['then']}")
        if not 0 < r["cf"] <= 1:
            problems.append(f"Aturan {r['id']} punya CF di luar (0, 1]: {r['cf']}")
        # Dua aturan dengan premis dan kesimpulan sama = duplikat yang menggandakan bobot.
        signature = (frozenset(r["if"]), r["then"])
        if signature in seen_signatures:
            problems.append(f"Aturan {r['id']} duplikat dari {seen_signatures[signature]}")
        seen_signatures[signature] = r["id"]

    for pair in raw["exclusive_pairs"]:
        for p in pair:
            if p not in symptom_ids:
                problems.append(f"exclusive_pairs memakai gejala tidak dikenal: {p}")

    used = {r["then"] for r in raw["rules"]}
    for d in diagnosis_ids:
        if d not in used:
            problems.append(f"Diagnosis {d} tidak punya aturan sama sekali")
    return problems


def load_knowledge_base(path: Path = KB_PATH) -> KnowledgeBase:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KnowledgeBaseError(f"Gagal membaca basis pengetahuan {path}: {exc}") from exc

    problems = validate(raw)
    if problems:
        raise KnowledgeBaseError("Basis pengetahuan tidak valid:\n- " + "\n- ".join(problems))

    return KnowledgeBase(
        meta=raw["meta"],
        categories=raw["categories"],
        cf_levels=raw["cf_levels"],
        exclusive_pairs=raw["exclusive_pairs"],
        symptoms={s["id"]: s for s in raw["symptoms"]},
        diagnoses={d["id"]: d for d in raw["diagnoses"]},
        rules=[Rule(r["id"], tuple(r["if"]), r["then"], float(r["cf"])) for r in raw["rules"]],
    )
