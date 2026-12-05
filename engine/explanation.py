"""Fasilitas penjelasan versi teks (dipakai CLI)."""


def format_text(result, top_n=3):
    """Ubah hasil diagnosis menjadi teks penjelasan: kesimpulan, aturan aktif, dan perhitungannya."""
    lines = []
    for warning in result["warnings"]:
        lines.append(f"[!] {warning}")
    if result["message"]:
        lines.append(result["message"])
        return "\n".join(lines)

    lines.append(f"{result['fired_count']} dari {result['total_rules']} aturan menyala.\n")
    for rank, d in enumerate(result["diagnoses"][:top_n], start=1):
        lines.append(f"{rank}. {d['name']}  -  {d['percent']}% ({d['label']})")
        lines.append(f"   {d['description']}")
        lines.append("   Aturan yang menyala:")
        for rule in d["fired_rules"]:
            premis = " DAN ".join(f"{p['id']}({p['cf']:.1f})" for p in rule["premises"])
            lines.append(f"     {rule['id']}: JIKA {premis}")
            lines.append(f"       bukti = min = {rule['evidence']:.2f}; "
                         f"CF = {rule['expert_cf']:.2f} x {rule['evidence']:.2f} = {rule['cf']:.3f}")
        for step in d["steps"][1:]:
            lines.append(f"     gabung {step['rule']}: {step['before']:.3f} + {step['rule_cf']:.3f}"
                         f" x (1 - {step['before']:.3f}) = {step['after']:.3f}")
        lines.append("   Saran penanganan:")
        lines.extend(f"     - {s}" for s in d["solutions"])
        lines.append("")
    return "\n".join(lines).rstrip()
