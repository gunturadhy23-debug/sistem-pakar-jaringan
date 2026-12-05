"""Mesin inferensi: Forward Chaining + Certainty Factor.

Alur (siklus recognize-act):
 1. Working memory diisi fakta dari jawaban pengguna (gejala -> CF pengguna).
 2. Match   : cari aturan yang semua premisnya ada di working memory (CF >= ambang).
 3. Resolve : aturan yang sudah menyala tidak dipakai lagi (refraction).
 4. Act     : hitung CF aturan lalu gabungkan ke diagnosis yang dituju.
 5. Ulangi sampai tidak ada aturan baru yang menyala, lalu urutkan diagnosis.
"""
from dataclasses import dataclass, field

from engine import certainty
from knowledge_base.loader import KnowledgeBase

# Gejala dianggap "ada" jika CF dari pengguna minimal sebesar ini.
PREMISE_THRESHOLD = 0.2
# Dua gejala yang saling meniadakan memicu peringatan jika keduanya sekuat ini.
CONFLICT_THRESHOLD = 0.6


class InputError(ValueError):
    """Dilempar saat format input tidak bisa diproses (bukan sekadar gejala kosong)."""


@dataclass
class FiredRule:
    rule_id: str
    premises: dict          # id gejala -> CF pengguna
    evidence: float         # min(CF premis)
    expert_cf: float
    cf: float               # expert_cf x evidence


@dataclass
class Diagnosis:
    id: str
    cf: float = 0.0
    fired: list = field(default_factory=list)
    steps: list = field(default_factory=list)  # jejak penggabungan CF


class InferenceEngine:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb

    # ---------- input ----------
    def _build_working_memory(self, facts):
        """Validasi input dan kembalikan (working_memory, warnings)."""
        if not isinstance(facts, dict):
            raise InputError("Input harus berupa dictionary {id_gejala: nilai_cf}.")
        memory, warnings = {}, []
        for symptom_id, value in facts.items():
            if symptom_id not in self.kb.symptoms:
                warnings.append(f"Gejala {symptom_id} tidak dikenal dan diabaikan.")
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise InputError(f"Nilai {symptom_id} harus angka 0..1, bukan {value!r}.")
            if not 0 <= value <= 1:
                raise InputError(f"Nilai {symptom_id} di luar rentang 0..1: {value}.")
            if value > 0:
                memory[symptom_id] = float(value)
        for a, b in self.kb.exclusive_pairs:
            if memory.get(a, 0) >= CONFLICT_THRESHOLD and memory.get(b, 0) >= CONFLICT_THRESHOLD:
                warnings.append(
                    f"Gejala {a} dan {b} saling bertentangan. Periksa kembali jawaban Anda.")
        return memory, warnings

    # ---------- inferensi ----------
    def diagnose(self, facts):
        memory, warnings = self._build_working_memory(facts)
        agenda = list(self.kb.rules)
        results = {}
        fired_total = 0

        progress = True
        while progress:                      # satu putaran = satu siklus match-resolve-act
            progress = False
            for rule in list(agenda):
                if all(memory.get(p, 0) >= PREMISE_THRESHOLD for p in rule.premises):
                    agenda.remove(rule)      # refraction: tiap aturan menyala maksimal sekali
                    self._fire(rule, memory, results)
                    fired_total += 1
                    progress = True

        ranked = sorted(results.values(), key=lambda d: (-d.cf, d.id))
        return self._to_dict(memory, warnings, ranked, fired_total)

    def _fire(self, rule, memory, results):
        premises = {p: memory[p] for p in rule.premises}
        evidence = certainty.evidence_strength(premises.values())
        cf = certainty.rule_cf(rule.cf, evidence)
        diagnosis = results.setdefault(rule.conclusion, Diagnosis(rule.conclusion))
        before = diagnosis.cf
        diagnosis.cf = cf if not diagnosis.fired else certainty.combine(before, cf)
        diagnosis.fired.append(FiredRule(rule.id, premises, evidence, rule.cf, cf))
        diagnosis.steps.append({"rule": rule.id, "rule_cf": cf,
                                "before": before if diagnosis.fired[:-1] else None,
                                "after": diagnosis.cf})

    # ---------- keluaran ----------
    def _to_dict(self, memory, warnings, ranked, fired_total):
        symptoms, diagnoses = self.kb.symptoms, self.kb.diagnoses
        output = []
        for d in ranked:
            info = diagnoses[d.id]
            output.append({
                "id": d.id,
                "name": info["name"],
                "description": info["description"],
                "solutions": info["solutions"],
                "cf": round(d.cf, 4),
                "percent": round(d.cf * 100, 1),
                "label": certainty.interpret(d.cf),
                "fired_rules": [{
                    "id": f.rule_id,
                    "premises": [{"id": p, "text": symptoms[p]["text"], "cf": cf}
                                 for p, cf in f.premises.items()],
                    "evidence": round(f.evidence, 4),
                    "expert_cf": f.expert_cf,
                    "cf": round(f.cf, 4),
                } for f in d.fired],
                "steps": [{"rule": s["rule"], "rule_cf": round(s["rule_cf"], 4),
                           "before": None if s["before"] is None else round(s["before"], 4),
                           "after": round(s["after"], 4)} for s in d.steps],
            })
        if not memory:
            message = "Belum ada gejala yang dipilih."
        elif not output:
            message = ("Tidak ada aturan yang cocok dengan kombinasi gejala ini. "
                       "Tambahkan gejala lain atau hubungi teknisi jaringan.")
        else:
            message = ""
        return {"facts": memory, "warnings": warnings, "diagnoses": output,
                "fired_count": fired_total, "total_rules": len(self.kb.rules),
                "message": message}
