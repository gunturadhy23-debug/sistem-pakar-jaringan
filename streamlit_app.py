"""Antarmuka Streamlit untuk deploy online (Streamlit Community Cloud).

Memakai mesin inferensi dan basis pengetahuan yang sama dengan versi lokal.
Jalankan lokal:  streamlit run streamlit_app.py
"""
import json
from pathlib import Path

import streamlit as st

from engine.inference_engine import InferenceEngine
from knowledge_base.loader import load_knowledge_base

EXAMPLES_PATH = Path(__file__).parent / "tests" / "test_cases.json"

st.set_page_config(page_title="Cek Jaringan", page_icon="🔌", layout="wide")


@st.cache_resource
def get_engine():
    return InferenceEngine(load_knowledge_base())


@st.cache_data
def get_examples():
    cases = json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))
    return {c["name"]: c["facts"] for c in cases if c["facts"]}


engine = get_engine()
kb = engine.kb
labels = [level["label"] for level in kb.cf_levels]
value_of = {level["label"]: level["value"] for level in kb.cf_levels}
label_of = {level["value"]: level["label"] for level in kb.cf_levels}


# ---------- callback tombol (dijalankan sebelum halaman digambar ulang) ----------
def load_example():
    facts = get_examples()[st.session_state["example_choice"]]
    for symptom_id in kb.symptoms:
        st.session_state[symptom_id] = label_of[facts.get(symptom_id, 0.0)]


def reset_all():
    for symptom_id in kb.symptoms:
        st.session_state[symptom_id] = labels[0]


# ---------- tampilan ----------
st.title("Cek Jaringan")
st.caption(f"Sistem pakar diagnosis LAN/WiFi - {kb.meta['method']}, {len(kb.rules)} aturan")

left, right = st.columns([1.2, 1], gap="large")
facts = {}

with left:
    st.subheader("Tandai gejala yang kamu lihat")
    st.write("Geser untuk menunjukkan seberapa yakin kamu. Hasil diperbarui otomatis.")

    c1, c2, c3 = st.columns([3, 1, 1])
    c1.selectbox("Kasus contoh", list(get_examples()), key="example_choice")
    c2.button("Pakai contoh", on_click=load_example, use_container_width=True)
    c3.button("Kosongkan", on_click=reset_all, use_container_width=True)

    for category in kb.categories:
        st.markdown(f"#### {category['title']}")
        for symptom in kb.symptoms.values():
            if symptom["category"] != category["id"]:
                continue
            choice = st.select_slider(
                f"{symptom['id']}  {symptom['text']}", options=labels, value=labels[0],
                key=symptom["id"], help=symptom["hint"])
            if value_of[choice] > 0:
                facts[symptom["id"]] = value_of[choice]

with right:
    st.subheader("Hasil diagnosis")
    result = engine.diagnose(facts)
    for warning in result["warnings"]:
        st.warning(warning)

    if result["message"]:
        st.info(result["message"])
    else:
        st.caption(f"{result['fired_count']} dari {result['total_rules']} aturan menyala.")
        for index, dx in enumerate(result["diagnoses"]):
            with st.container(border=True):
                if index == 0:
                    st.markdown("**Paling mungkin**")
                st.markdown(f"**{dx['name']}**")
                st.progress(dx["cf"], text=f"{dx['percent']:.0f}% - {dx['label']}")
                st.write(dx["description"])
                st.markdown("**Yang bisa dicoba**")
                for solution in dx["solutions"]:
                    st.markdown(f"- {solution}")

                with st.expander(f"Kenapa hasilnya begini? ({len(dx['fired_rules'])} aturan)"):
                    lines = []
                    for rule in dx["fired_rules"]:
                        premises = " DAN ".join(f"{p['id']}({p['cf']:.1f})" for p in rule["premises"])
                        lines.append(f"{rule['id']}: JIKA {premises}")
                        lines.append(f"  bukti = min = {rule['evidence']:.2f}")
                        lines.append(f"  CF = {rule['expert_cf']:.2f} x {rule['evidence']:.2f} = {rule['cf']:.3f}")
                    for step in dx["steps"][1:]:
                        lines.append(f"Gabung {step['rule']}: {step['before']:.3f} + "
                                     f"{step['rule_cf']:.3f} x (1 - {step['before']:.3f}) = {step['after']:.3f}")
                    st.code("\n".join(lines), language=None)

st.divider()
st.caption("Aplikasi edukatif. Bobot aturan adalah estimasi pakar, hasilnya petunjuk awal pemeriksaan.")
