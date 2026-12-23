import plotly.graph_objects as go
import streamlit as st

import conteudo
import lib
import nucleo

ss = st.session_state
data = lib.store()

nucleo.pagina_topo("As matérias que PC-AM, PRF e PF cobram em comum. O que você estuda aqui na PC-AM já conta para a PRF e a PF.")

# ---------------------------------------------------------------- progress on the shared subjects, PC-AM side
qstats = data.get("qstats", {})
qs = lib.questions()
linhas = []
for d in nucleo.NUCLEO_DISC:
    dq = [q for q in qs if q["disciplina"] == d]
    t = sum(qstats.get(q["id"], {}).get("t", 0) for q in dq)
    a = sum(qstats.get(q["id"], {}).get("a", 0) for q in dq)
    linhas.append({"disc": d, "inv": sum(1 for q in dq if q["cargo"] == lib.INV), "qui": sum(1 for q in dq if q["cargo"] == lib.QUI),
                   "t": t, "a": a, "base": d in conteudo.BASE,
                   "assuntos": sorted({f"{d} · {q['assunto']}" for q in dq})})

t_all = sum(r["t"] for r in linhas)
n_inv = sum(r["inv"] for r in linhas)
n_qui = sum(r["qui"] for r in linhas)

with lib.card("nuc_pcam"):
    lib.card_title("Seu núcleo comum na PC-AM",
                   f"Nas provas de 2022: {n_inv} das 80 questões de Investigador e {n_qui} das 80 de Perito Química são do núcleo comum.")
    c1, c2 = st.columns([1.4, 1], gap="large")
    with c1:
        ordem = list(reversed(linhas))
        y = [r["disc"].replace("Raciocínio Lógico-Matemático", "Raciocínio Lógico").replace("Direito ", "Dir. ") for r in ordem]
        fig = go.Figure()
        fig.add_bar(y=y, x=[r["inv"] for r in ordem], orientation="h", name="Investigador",
                    marker=dict(color=lib.BLUE, cornerradius=4), hovertemplate="%{y}: %{x} questões (Investigador)<extra></extra>")
        fig.add_bar(y=y, x=[r["qui"] for r in ordem], orientation="h", name="Perito Química",
                    marker=dict(color=lib.GREEN, cornerradius=4), hovertemplate="%{y}: %{x} questões (Perito)<extra></extra>")
        fig.update_layout(barmode="group", bargap=0.3)
        lib.plot(lib.style(fig, 300, legend=True), key="nuc_bar")
    with c2:
        lib.kpis([
            ("Questões do núcleo", f"{n_inv + n_qui}", f"Investigador {n_inv} · Perito {n_qui}", lib.BLUE),
            ("Acerto no núcleo", f"{sum(r['a'] for r in linhas) / t_all * 100:.0f}%" if t_all else "—",
             f"{t_all} respostas" if t_all else "faça um treino", lib.GREEN),
        ])
        tab = [{"Disciplina": r["disc"], "Matérias base": "sim" if r["base"] else "não",
                "Acerto": f"{r['a'] / r['t'] * 100:.0f}%" if r["t"] else "—"} for r in linhas]
        st.dataframe(tab, hide_index=True, width="stretch")
        if st.button("Treinar só o núcleo comum", type="primary", width="stretch"):
            ss["preset"] = {"modo": "Por assunto", "cargo": "Os dois", "assuntos": [a for r in linhas for a in r["assuntos"]], "qtd": "30"}
            st.switch_page("views/simulado.py")
    fora = [r["disc"] for r in linhas if not r["base"]]
    if fora:
        st.caption(f"{' e '.join(fora)} {'fazem' if len(fora) > 1 else 'faz'} parte do núcleo comum, mas não {'estão' if len(fora) > 1 else 'está'} "
                   "nas Matérias base: treine pelo Simulado (Por assunto). Os resumos delas aparecem na correção das questões.")

nucleo.pagina_fim()
