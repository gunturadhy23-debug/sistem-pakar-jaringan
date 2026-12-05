"""Rumus Certainty Factor (model MYCIN), hanya untuk bukti positif (0..1)."""


def evidence_strength(premise_cfs):
    """Premis dihubungkan AND, maka kekuatan bukti = CF premis terlemah."""
    return min(premise_cfs)


def rule_cf(expert_cf, evidence):
    """CF hasil satu aturan = CF pakar x kekuatan bukti."""
    return expert_cf * evidence


def combine(cf_old, cf_new):
    """Gabungkan dua aturan yang menyimpulkan diagnosis yang sama.

    CF_gabungan = CF_lama + CF_baru x (1 - CF_lama)
    Hasil selalu naik tapi tidak pernah melewati 1.
    """
    return cf_old + cf_new * (1 - cf_old)


def interpret(cf):
    """Terjemahkan nilai CF ke label yang mudah dibaca."""
    if cf >= 0.8:
        return "Sangat mungkin"
    if cf >= 0.6:
        return "Mungkin"
    if cf >= 0.4:
        return "Kemungkinan sedang"
    return "Kemungkinan kecil"
