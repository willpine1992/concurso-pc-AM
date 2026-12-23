import streamlit as st

st.set_page_config(page_title="Estudo PC-AM", page_icon="🎯", layout="wide", initial_sidebar_state="collapsed")

import lib  # noqa: E402

lib.setup_page()

pages = [
    st.Page("views/painel.py", title="Painel", icon=":material/space_dashboard:", default=True),
    st.Page("views/materias_base.py", title="Matérias base", icon=":material/menu_book:"),
    st.Page("views/cronograma.py", title="Cronograma", icon=":material/calendar_month:"),
    st.Page("views/nucleo.py", title="Núcleo comum", icon=":material/hub:"),
    st.Page("views/o_que_cai.py", title="O que cai", icon=":material/insights:"),
    st.Page("views/simulado.py", title="Simulado", icon=":material/timer:"),
    st.Page("views/caderno.py", title="Caderno de Erros", icon=":material/edit_note:"),
]
st.navigation(pages, position="top").run()
