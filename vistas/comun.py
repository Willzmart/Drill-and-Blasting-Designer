import streamlit as st


def num(label, value, **kw):
    return st.number_input(label, value=float(value), **kw)


def metric_row(items):
    cols = st.columns(len(items))
    for col, (lab, val) in zip(cols, items):
        col.metric(lab, val)


def veredicto(ok: bool, texto: str):
    (st.success if ok else st.error)(("✅ " if ok else "❌ ") + texto)
