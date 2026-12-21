import plotly.graph_objects as go
import streamlit as st

import lib

data = lib.store()
qstats = data.get("qstats", {})

top_l, top_r = st.columns([3, 2], vertical_alignment="bottom")
with top_l:
    lib.hero("O que cai na prova", "Todas as questões da prova FGV 2022, por disciplina e assunto. Use para decidir a ordem do estudo.")
with top_r:
    cargos = lib.cargo_picker()

qs = lib.questions(cargos)
both = len(cargos) == 2
rows = lib.topic_table(cargos, qstats)

# ---------------------------------------------------------------- KPIs
if both:
    lib.kpis([
        ("Vagas (edital 2021)", "200 + 3", "Investigador + Perito Química", lib.NAVY),
        ("Salário inicial", "R$ 12,9k · 16,2k", "Investigador · Perito", lib.NAVY),
        ("Questões no banco", f"{len(qs)}", "80 por prova, gabarito definitivo", lib.BLUE),
        ("Para passar", "48 / 80", "mínimo de acertos na objetiva", lib.GREEN),
        ("Assuntos diferentes", f"{len(rows)}", f"{len({r['disciplina'] for r in rows})} disciplinas", lib.BLUE),
    ])
else:
    c = cargos[0]
    e = lib.EDITAL[c]
    lib.kpis([
        ("Vagas (edital 2021)", f"{e['vagas']}", lib.CARGO_SHORT[c], lib.CARGO_COLOR[c]),
        ("Salário inicial", e["salario"], "40h semanais", lib.NAVY),
        ("Prova objetiva", "80 questões", "4h30, já com a discursiva", lib.BLUE),
        ("Para passar", "48 / 80", "mínimo de acertos (60%)", lib.GREEN),
        ("Assuntos diferentes", f"{len(rows)}", f"{len({r['disciplina'] for r in rows})} disciplinas", lib.BLUE),
    ])

# ---------------------------------------------------------------- weight per discipline + treemap
c1, c2 = st.columns([1, 1.25], gap="medium")
with c1:
    with lib.card("peso"):
        lib.card_title("Peso de cada disciplina", "Número de questões na prova objetiva. Cada questão vale 1 ponto.")
        cnt = lib.disc_counts(cargos)
        total_by_disc = {}
        for cg in cargos:
            for d, n in cnt[cg].items():
                total_by_disc[d] = total_by_disc.get(d, 0) + n
        order = sorted(total_by_disc, key=lambda d: total_by_disc[d])
        fig = go.Figure()
        for cg in cargos:
            vals = [cnt[cg].get(d, 0) for d in order]
            fig.add_trace(go.Bar(
                y=order, x=vals, orientation="h", name=lib.CARGO_SHORT[cg],
                marker=dict(color=lib.CARGO_COLOR[cg], cornerradius=4, line=dict(color="white", width=2)),
                text=[str(v) if v else "" for v in vals], textposition="outside", textfont=dict(color=lib.TEXT),
                cliponaxis=False, hovertemplate="%{y}: %{x} questões<extra>" + lib.CARGO_SHORT[cg] + "</extra>"))
        fig.update_layout(barmode="group", bargroupgap=0.08)
        fig.update_xaxes(showgrid=False, showticklabels=False)
        lib.plot(lib.style(fig, max(320, len(order) * (44 if both else 30) + 50), legend=both), key="peso")

with c2:
    with lib.card("tree"):
        lib.card_title("Mapa dos assuntos", "Área = número de questões. Toque numa disciplina para ver os assuntos dela; toque na barra de cima para voltar.")
        labels, parents, values, ids = [], [], [], []
        discs = {}
        for r in rows:
            discs[r["disciplina"]] = discs.get(r["disciplina"], 0) + r["questoes"]
        ids.append("Prova"); labels.append("Prova inteira"); parents.append(""); values.append(sum(discs.values()))
        for d, n in discs.items():
            ids.append(d); labels.append(d); parents.append("Prova"); values.append(n)
        for r in rows:
            ids.append(f"{r['disciplina']}/{r['assunto']}"); labels.append(r["assunto"])
            parents.append(r["disciplina"]); values.append(r["questoes"])
        vmax_d = max(discs.values())
        vmax_a = max(r["questoes"] for r in rows)

        def tone(v, vmax):
            i = 1 + round((len(lib.SEQ) - 2) * (v / vmax))
            return lib.SEQ[min(i, len(lib.SEQ) - 1)]
        colors = ["rgba(0,0,0,0)"] + [tone(discs[d], vmax_d) for d in discs] + [tone(r["questoes"], vmax_a) for r in rows]
        dark = {lib.SEQ[i] for i in range(3, len(lib.SEQ))}
        tcolors = [lib.NAVY] + ["white" if c in dark else lib.NAVY for c in colors[1:]]
        fig = go.Figure(go.Treemap(
            ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
            marker=dict(colors=colors, line=dict(color="white", width=3), cornerradius=8),
            insidetextfont=dict(family="Inter, sans-serif", size=15, color=tcolors),
            texttemplate="<b>%{label}</b><br>%{value} questões", hovertemplate="%{label}: %{value} questões<extra></extra>",
            maxdepth=2, tiling=dict(pad=4), pathbar=dict(visible=True, thickness=26, textfont=dict(size=13))))
        lib.plot(lib.style(fig, 470), key="tree")

# ---------------------------------------------------------------- overlap between the two exams
if both:
    with lib.card("comum"):
        cnt = lib.disc_counts(cargos)
        inv, qui = cnt[lib.INV], cnt[lib.QUI]
        comuns = sorted(set(inv) & set(qui), key=lambda d: -(inv[d] + qui[d]))
        n_q = sum(qui[d] for d in comuns)
        n_i = sum(inv[d] for d in comuns)
        lib.card_title("Estudo que vale para as duas provas",
                       f"{n_i} das 80 questões de Investigador e {n_q} das 80 de Perito Química são de disciplinas que caem nas duas.")
        cols = st.columns(len(comuns))
        for col, d in zip(cols, comuns):
            col.markdown(f"<div class='kpi' style='--c:{lib.NAVY}'><div class='k'>{d}</div>"
                         f"<div class='v' style='font-size:1.35rem'>{inv[d]} · {qui[d]}</div><div class='s'>Invest. · Perito</div></div>",
                         unsafe_allow_html=True)
        so_inv = sorted(set(inv) - set(qui))
        so_qui = sorted(set(qui) - set(inv))
        st.caption(f"Só Investigador: {', '.join(f'{d} ({inv[d]})' for d in so_inv)}. "
                   f"Só Perito Química: {', '.join(f'{d} ({qui[d]})' for d in so_qui)}.")

# ---------------------------------------------------------------- table of topics
with lib.card("tabela"):
    lib.card_title("Todos os assuntos", "Marque as linhas e toque em Treinar para montar um simulado só com esses assuntos.")
    f1, f2, f3 = st.columns([1.1, 1.6, 1.3], vertical_alignment="bottom")
    with f1:
        so_freq = st.toggle("Só os mais frequentes (2+ questões)", value=False)
    with f2:
        dsel = st.multiselect("Disciplinas", sorted({r["disciplina"] for r in rows}), placeholder="Todas as disciplinas")
    with f3:
        busca = st.text_input("Buscar", placeholder="Buscar assunto…", label_visibility="collapsed")
    shown = [r for r in rows if (not so_freq or r["questoes"] >= 2) and (not dsel or r["disciplina"] in dsel)
             and (not busca or busca.lower() in (r["assunto"] + " " + r["disciplina"]).lower())]
    total = len(qs)
    table = [{
        "Disciplina": r["disciplina"], "Assunto": r["assunto"], "Questões": r["questoes"],
        "% da prova": r["questoes"] / total * 100 if total else 0,
        "Cargos": r["cargos"],
        "Seu acerto": (r["acerto"] * 100) if r["acerto"] is not None else None,
        "Aulas": lib.youtube(r["assunto"], r["disciplina"]),
    } for r in shown]
    mx = max((r["questoes"] for r in shown), default=1)
    ev = st.dataframe(
        table, hide_index=True, width="stretch", height=min(620, 38 + 35 * max(1, len(table))),
        on_select="rerun", selection_mode="multi-row", key="tbl",
        column_config={
            "Questões": st.column_config.ProgressColumn("Questões", min_value=0, max_value=mx, format="%d"),
            "% da prova": st.column_config.NumberColumn("% da prova", format="%.1f%%"),
            "Seu acerto": st.column_config.ProgressColumn("Seu acerto", min_value=0, max_value=100, format="%.0f%%"),
            "Aulas": st.column_config.LinkColumn("Aulas", display_text="▶ YouTube"),
        })
    sel = ev.selection.rows if ev and ev.selection else []
    b1, b2 = st.columns([1, 3], vertical_alignment="center")
    with b1:
        if st.button(f"Treinar {len(sel)} assunto(s) →" if sel else "Treinar os assuntos listados →", type="primary",
                     width="stretch", disabled=not table):
            picked = [shown[i] for i in sel] if sel else shown
            st.session_state["preset"] = {"modo": "Por assunto", "assuntos": [f"{r['disciplina']} · {r['assunto']}" for r in picked],
                                          "cargo": st.session_state.get("cargo_global", "Os dois")}
            st.switch_page("views/simulado.py")
    with b2:
        st.caption(f"{len(table)} assuntos · {sum(r['questoes'] for r in shown)} questões. Os links abrem uma busca no YouTube sobre o assunto. "
                   "A base é um único concurso, então use a frequência para ordenar o estudo, não para pular o edital.")
