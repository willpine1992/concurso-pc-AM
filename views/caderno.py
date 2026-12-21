from collections import Counter

import plotly.graph_objects as go
import streamlit as st

import conteudo
import lib

data = lib.store()
byid = lib.by_id()

top_l, top_r = st.columns([3, 2], vertical_alignment="bottom")
with top_l:
    lib.hero("Caderno de Erros", "A página mais importante: uma linha por erro, com o erro e a correção. Tudo é salvo automaticamente neste iPad.")
with top_r:
    cargos = lib.cargo_picker()

erros = {i: e for i, e in data.get("erros", {}).items() if i in byid and byid[i]["cargo"] in cargos}
sem_nota = sum(1 for e in erros.values() if not (e.get("nota") or "").strip())
recup = sum(1 for e in erros.values() if e.get("revisao"))
lib.kpis([
    ("Questões no caderno", f"{len(erros)}", "erradas ou em branco", lib.RED if erros else lib.GREEN),
    ("Sem anotação", f"{sem_nota}", "falta escrever o erro e a correção", lib.NAVY),
    ("Recuperadas", f"{recup}", "acertou depois de errar", lib.GREEN),
    ("Disciplina com mais erros", Counter(byid[i]["disciplina"] for i in erros).most_common(1)[0][0] if erros else "—", "", lib.BLUE),
])

c1, c2 = st.columns([1.6, 1], gap="medium")
with c2:
    with lib.card("cad_chart"):
        lib.card_title("Onde estão os erros")
        if erros:
            cnt = Counter(byid[i]["disciplina"] for i in erros).most_common()
            cnt.reverse()
            fig = go.Figure(go.Bar(x=[v for _, v in cnt], y=[k for k, _ in cnt], orientation="h",
                                   marker=dict(color=lib.RED, cornerradius=4), text=[v for _, v in cnt], textposition="outside",
                                   cliponaxis=False, textfont=dict(color=lib.TEXT), hovertemplate="%{y}: %{x}<extra></extra>", width=0.6))
            fig.update_xaxes(showgrid=False, showticklabels=False)
            lib.plot(lib.style(fig, 60 + 38 * len(cnt)), key="cadbar")
        else:
            st.info("Sem erros por enquanto.", icon=":material/check_circle:")
        if st.button("Treinar meus erros →", type="primary", width="stretch", disabled=not erros):
            st.session_state["preset"] = {"modo": "Meus erros", "cargo": st.session_state.get("cargo_global", "Os dois")}
            st.switch_page("views/simulado.py")
with c1:
    with lib.card("cad_list"):
        lib.card_title("Seus erros", "Abra a questão, entenda o erro e escreva a correção com as suas palavras.")
        lib.component("caderno", key="caderno_" + "_".join(sorted(cargos)), sid="cad_" + str(data.get("rev")),
                      questoes=[byid[i] for i in erros], cargo_filter=cargos,
                      estudo=conteudo.pacote([byid[i] for i in erros]))
