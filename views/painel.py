import json
from datetime import date, datetime, timedelta

import plotly.graph_objects as go
import streamlit as st

import lib

data = lib.store()
hist = data.get("historico", [])
qstats = data.get("qstats", {})
erros = data.get("erros", {})
byid = lib.by_id()

top_l, top_r = st.columns([3, 2], vertical_alignment="bottom")
with top_l:
    lib.hero("Painel de estudos", "PC-AM · Investigador e Perito Criminal (Química) · base: prova FGV 2022")
with top_r:
    cargos = lib.cargo_picker()

# ---------------------------------------------------------------- KPIs
mine = {i: s for i, s in qstats.items() if i in byid and byid[i]["cargo"] in cargos}
tent = sum(s.get("t", 0) for s in mine.values())
acer = sum(s.get("a", 0) for s in mine.values())
pct = round(acer / tent * 100) if tent else None
sims = [h for h in hist if h.get("tipo") == "simulado"]
minutos = sum(h.get("minutos", 0) for h in hist)
n_err = sum(1 for i in erros if i in byid and byid[i]["cargo"] in cargos)
banco = len(lib.questions(cargos))
vistas = len(mine)

lib.kpis([
    ("Questões resolvidas", f"{tent}", f"{vistas} de {banco} do banco já vistas", lib.BLUE),
    ("Acerto geral", f"{pct}%" if pct is not None else "—", "corte: 60% (48 de 80)", lib.GREEN if (pct or 0) >= 60 else lib.BLUE),
    ("Tempo de estudo", f"{minutos // 60}h{minutos % 60:02d}", "blocos + simulados registrados", lib.NAVY),
    ("Simulados", f"{len(sims)}", f"último: {datetime.fromtimestamp(sims[-1]['data'] / 1000):%d/%m}" if sims else "nenhum ainda", lib.BLUE),
    ("Caderno de Erros", f"{n_err}", "questões para revisar", lib.RED if n_err else lib.GREEN),
])

# ---------------------------------------------------------------- today in the schedule
import crono
_cfg = crono.migrar(lib.crono_get(data))
with lib.card("hoje_crono"):
    h1, h2 = st.columns([5, 1.3], vertical_alignment="center")
    if _cfg:
        _plan = crono.gerar(_cfg, qstats)
        _done = _cfg.get("done", {})
        _pend = [x for x in _plan["slots"] if x["id"] not in _done]
        if _pend:
            _ult = max((x["n"] for x in _plan["slots"] if x["id"] in _done), default=0)
            _x = next((x for x in _pend if x["n"] > _ult), _pend[0])
            h1.markdown(f"**Próximo bloco do cronograma** (#{_x['n']} de {len(_plan['slots'])}): {_x['titulo']}"
                        + (f" · {_x['disciplina']}" if _x["disciplina"] else ""))
        else:
            h1.markdown("**Cronograma concluído.** Mantenha simulados e Caderno de Erros até a prova.")
        h2.page_link("views/cronograma.py", label="Abrir cronograma", icon=":material/format_list_numbered:")
    else:
        h1.markdown("**Ainda sem cronograma.** Monte uma trilha de blocos pelo peso de cada assunto na prova.")
        h2.page_link("views/cronograma.py", label="Montar agora", icon=":material/format_list_numbered:")

# ---------------------------------------------------------------- row 1: bloco + prioridades
c1, c2 = st.columns([1.35, 1], gap="medium")
with c1:
    with lib.card("bloco"):
        lib.card_title("Bloco de estudo · 60 min", "Toque em Iniciar. O timer avisa com um bipe a cada troca de etapa. No fim, registre o bloco.")
        lib.component("bloco", key="bloco", sid="bloco")

with c2:
    with lib.card("prio"):
        lib.card_title("O que estudar agora", "Peso do assunto na prova × sua taxa de erro. Assuntos que você ainda não treinou contam como 50% de erro.")
        rows = sorted(lib.topic_table(cargos, qstats), key=lambda r: -r["prioridade"])[:6]
        mx = max((r["prioridade"] for r in rows), default=1) or 1
        html = ""
        for r in rows:
            meu = f"seu acerto {round(r['acerto'] * 100)}%" if r["acerto"] is not None else "ainda não treinado"
            html += (f"<div class='prio'><div><div class='t'>{r['assunto']}</div>"
                     f"<div class='d'>{r['disciplina']} · {r['questoes']} questão(ões) · {meu}</div></div>"
                     f"<a href='{lib.youtube(r['assunto'], r['disciplina'])}' target='_blank'>▶ Aulas</a>"
                     f"<div class='bar'><div style='width:{r['prioridade'] / mx * 100:.0f}%'></div></div></div>")
        st.markdown(html, unsafe_allow_html=True)
        if st.button("Treinar estes assuntos →", type="primary", width="stretch"):
            st.session_state["preset"] = {"modo": "Por assunto", "assuntos": [f"{r['disciplina']} · {r['assunto']}" for r in rows],
                                          "cargo": st.session_state.get("cargo_global", "Os dois")}
            st.switch_page("views/simulado.py")

# ---------------------------------------------------------------- row 2: evolution + by discipline
c3, c4 = st.columns(2, gap="medium")
with c3:
    with lib.card("evol"):
        lib.card_title("Evolução do acerto nos simulados", "Cada ponto é um simulado. A linha tracejada é o corte da prova: 48 de 80 (60%).")
        ss = [h for h in sims if (h.get("cargo") in cargos or h.get("cargo") == "Os dois") and h.get("total")]
        if not ss:
            st.info("Faça o primeiro simulado para ver a sua curva aqui.", icon=":material/timer:")
        else:
            xs = [f"#{i + 1}" for i in range(len(ss))]
            ys = [h["acertos"] / h["total"] * 100 for h in ss]
            tips = [f"{datetime.fromtimestamp(h['data'] / 1000):%d/%m %H:%M} · {h['acertos']}/{h['total']} · {h.get('modo', '')} · "
                    f"{lib.CARGO_SHORT.get(h.get('cargo'), h.get('cargo'))}" for h in ss]
            fig = go.Figure()
            fig.add_hrect(y0=60, y1=100, fillcolor=lib.GREEN, opacity=0.06, line_width=0)
            fig.add_hline(y=60, line=dict(color=lib.GREEN, width=1.5, dash="dash"),
                          annotation_text="corte 60%", annotation_position="top left", annotation_font_color=lib.MUTED)
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=lib.BLUE, width=2, shape="spline"),
                                     marker=dict(size=9, color=lib.BLUE, line=dict(color="white", width=2)),
                                     customdata=tips, hovertemplate="%{y:.0f}% · %{customdata}<extra></extra>"))
            fig.update_yaxes(range=[0, 100], ticksuffix="%")
            fig.update_xaxes(type="category", title=dict(text="simulado", font=dict(color=lib.MUTED, size=12)))
            lib.plot(lib.style(fig, 300), key="evol")

with c4:
    with lib.card("disc"):
        lib.card_title("Seu acerto por disciplina", "Comprimento = seu acerto. Marcas: 60% (corte) e 80% (dominado).")
        agg = {}
        for i, s in mine.items():
            d = byid[i]["disciplina"]
            a = agg.setdefault(d, [0, 0])
            a[0] += s.get("a", 0)
            a[1] += s.get("t", 0)
        if not agg:
            st.info("Seu acerto por disciplina aparece depois do primeiro simulado.", icon=":material/insights:")
        else:
            items = sorted(agg.items(), key=lambda kv: kv[1][0] / kv[1][1])
            names = [k for k, _ in items]
            vals = [v[0] / v[1] * 100 for _, v in items]
            fig = go.Figure(go.Bar(x=vals, y=names, orientation="h", marker=dict(color=[lib.GREEN if v >= 80 else lib.BLUE for v in vals], cornerradius=4),
                                   text=[f"{v:.0f}%  ({items[i][1][0]}/{items[i][1][1]})" for i, v in enumerate(vals)], textposition="outside",
                                   textfont=dict(color=lib.TEXT), hovertemplate="%{y}: %{x:.0f}%<extra></extra>", cliponaxis=False, width=0.6))
            for x, c in ((60, lib.MUTED), (80, lib.GREEN)):
                fig.add_vline(x=x, line=dict(color=c, width=1.2, dash="dot"))
            fig.update_xaxes(range=[0, 118], ticksuffix="%", showgrid=False)
            lib.plot(lib.style(fig, 70 + 40 * len(names)), key="discbar")

# ---------------------------------------------------------------- row 3: consistency heatmap + recent sessions
c5, c6 = st.columns([1.2, 1], gap="medium")
with c5:
    with lib.card("const"):
        lib.card_title("Constância · últimas 5 semanas", "Minutos estudados por dia (blocos e simulados).")
        today = date.today()
        start = today - timedelta(days=today.weekday() + 28)
        mins = {}
        for h in hist:
            d = datetime.fromtimestamp(h["data"] / 1000).date()
            mins[d] = mins.get(d, 0) + h.get("minutos", 0)
        days = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        z, txt = [], []
        for w in range(5):
            zr, tr = [], []
            for d in range(7):
                day = start + timedelta(days=w * 7 + d)
                v = mins.get(day, 0) if day <= today else None
                zr.append(v)
                tr.append(f"{day:%d/%m}: {v} min" if v is not None else f"{day:%d/%m}")
            z.append(zr)
            txt.append(tr)
        fig = go.Figure(go.Heatmap(z=z, x=days, y=[f"sem {i + 1}" for i in range(5)], text=txt, hoverinfo="text",
                                   colorscale=[[0, "#edf2f6"], [0.001, lib.SEQ[0]], [0.5, lib.SEQ[3]], [1, lib.SEQ[6]]],
                                   zmin=0, zmax=max(60, max((v for r in z for v in r if v), default=60)),
                                   xgap=5, ygap=5, showscale=False))
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(side="top", showgrid=False)
        lib.plot(lib.style(fig, 230), key="heat")
        streak = 0
        d = today
        while mins.get(d, 0) > 0:
            streak += 1
            d -= timedelta(days=1)
        st.caption(f"Sequência atual: **{streak} dia(s)** seguidos estudando.")

with c6:
    with lib.card("recent"):
        lib.card_title("Últimas sessões")
        if not hist:
            st.info("Nada registrado ainda. Registre um bloco de estudo ou faça um simulado.", icon=":material/history:")
        else:
            rows = []
            for h in reversed(hist[-8:]):
                when = datetime.fromtimestamp(h["data"] / 1000).strftime("%d/%m %H:%M")
                if h.get("tipo") == "bloco":
                    rows.append({"Quando": when, "O quê": f"Bloco · {h.get('topico') or 'sem tópico'}", "Resultado": "—", "Min": h.get("minutos", 0)})
                else:
                    rows.append({"Quando": when, "O quê": f"Simulado · {h.get('modo', '')}",
                                 "Resultado": f"{h['acertos']}/{h['total']} ({round(h['acertos'] / h['total'] * 100) if h['total'] else 0}%)",
                                 "Min": h.get("minutos", 0)})
            st.dataframe(rows, hide_index=True, width="stretch")

# ---------------------------------------------------------------- backup
with st.expander("Backup do progresso (salvo só neste aparelho)", icon=":material/cloud_download:"):
    st.write("O progresso fica no Safari deste iPad. Baixe um backup de vez em quando. Para levar a outro aparelho, envie o arquivo lá.")
    payload = {k: data.get(k) for k in ("historico", "erros", "qstats", "crono", "mbase")}
    st.download_button("Baixar backup (.json)", json.dumps(payload, ensure_ascii=False), file_name=f"pcam-backup-{date.today()}.json",
                       mime="application/json", icon=":material/download:")
    up = st.file_uploader("Restaurar a partir de um backup", type="json")
    if up is not None and st.button("Restaurar este backup", type="primary"):
        try:
            restored = json.loads(up.getvalue().decode("utf-8"))
            assert isinstance(restored, dict) and "historico" in restored
            st.session_state["restore"] = (f"r{datetime.now().timestamp()}", restored)
            st.success("Backup enviado ao navegador. Ele aparece no painel em instantes.")
            st.rerun()
        except Exception:
            st.error("Arquivo inválido. Use um backup baixado por este painel.")
