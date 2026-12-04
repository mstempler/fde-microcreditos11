import streamlit as st

from playground_pe3.engine import METHODS, ROLES, decide
from playground_pe3.golden import CASES, evaluate

st.set_page_config(page_title="MicroCréditos11 · RAG Playground", layout="wide")


def show_decision(method, decision):
    with st.container(border=True):
        st.subheader(method)
        if decision.status == "Respondido":
            st.success(decision.status)
            st.write(decision.response)
            st.caption("Cita · " + ", ".join(decision.citations))
        elif decision.status == "Denegado":
            st.error(f"{decision.status} · {decision.response}")
        else:
            st.warning(f"{decision.status} · {decision.response}")

        if decision.hits:
            st.markdown("**Fragmentos autorizados**")
            for position, hit in enumerate(decision.hits, 1):
                fragment = hit.fragment
                with st.expander(f"{position}. {fragment.title} · {hit.score:.3f}"):
                    st.caption(
                        f"{fragment.id} · Coseno {hit.vector:.3f} · "
                        f"Coincidencia léxica {hit.lexical:.3f}"
                    )
                    st.write(fragment.text)


def load_example():
    example = next(case for case in CASES if case.label == st.session_state.example)
    st.session_state.role = example.role
    st.session_state.question = example.query
    st.session_state.pop("submitted", None)


st.caption("MICROCRÉDITOS11  /  PE3")
st.title("RAG Security & Decision Playground")
st.info("Demo sintética local. El rol es simulado y la respuesta cita texto ficticio. "
        "Un producto enterprise requiere identidad autenticada, permisos verificables y auditoría.")

with st.sidebar:
    st.header("Configurar consulta")
    st.selectbox("Cargar un ejemplo", [case.label for case in CASES], key="example",
                 on_change=load_example)
    role = st.selectbox("Rol simulado", ROLES, key="role")
    st.caption("Los permisos se aplican antes de puntuar los fragmentos.")

query_tab, golden_tab = st.tabs(("Consulta", "Golden Set"))
with query_tab:
    if "question" not in st.session_state:
        st.session_state.question = CASES[0].query
    with st.form("query"):
        question = st.text_area("Consulta libre", key="question",
                                max_chars=500, height=100)
        submitted = st.form_submit_button("Comparar métodos", type="primary")
    if submitted:
        st.session_state.submitted = (role, question)
    saved = st.session_state.get("submitted")
    if saved and saved[0] == role:
        left, right = st.columns(2)
        for column, method in zip((left, right), METHODS):
            with column:
                show_decision(method, decide(role, saved[1], method))
        st.caption("Vectorial usa coseno sobre términos normalizados. Híbrida combina "
                   "70% coseno y 30% coincidencia léxica. Umbral de respuesta 0,30. "
                   "Los puntajes expresan relevancia, no confianza.")
    elif saved:
        st.session_state.pop("submitted", None)

with golden_tab:
    st.subheader("Evaluación reproducible")
    answerable_count = sum(bool(case.source) for case in CASES)
    st.write(f"{len(CASES)} consultas fijas, {answerable_count} con cita esperada. "
             "Resultados del corpus sintético de la demo.")
    if st.button("Ejecutar Golden Set", type="primary"):
        metrics, rows = evaluate()
        st.table([{
            **row, "Recall@3": f"{row['Recall@3']:.0%}",
            "Citas correctas": f"{row['Citas correctas']:.0%}",
            "Decisiones correctas": f"{row['Decisiones correctas']:.0%}",
        } for row in metrics])
        details = ("Método", "Caso", "Rol", "Esperado", "Obtenido", "Cita correcta", "Fuga ACL")
        st.dataframe([{field: row[field] for field in details} for row in rows], hide_index=True)
