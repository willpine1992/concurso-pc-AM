import csv
import io
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import plotly.graph_objects as go
import streamlit as st

import crono
import lib

ss = st.session_state
data = lib.store()
cfg = lib.crono_get(data)
if cfg and "prova" not in cfg:  # erased
    cfg = None
HOJE = datetime.now(timezone(timedelta(hours=-4))).date()  # Manaus, no daylight saving


def ddmm(d: date) -> str:
    return f"{d:%d/%m}"


def config_ui(base: dict, key: str) -> dict | None:
    """Settings form. Returns the new settings when the user saves."""
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Cargo**")
        cargo = st.segmented_control("Cargo", list(lib.PICK), default=base["cargo"], key=f"{key}_cargo",
                                     label_visibility="collapsed") or base["cargo"]
        st.markdown("**Data da prova**")
        prova = st.date_input("Data da prova", value=date.fromisoformat(base["prova"]), min_value=HOJE + timedelta(days=14),
                              format="DD/MM/YYYY", key=f"{key}_prova", label_visibility="collapsed")
        st.caption("Sem edital novo ainda? Use uma data-alvo (ex.: 5 a 6 meses). Dá para mudar depois.")
    with c2:
        st.markdown("**Blocos de 60 min por dia**")
        blocos = st.segmented_control("Blocos", [1, 2, 3, 4], default=base["blocos"], key=f"{key}_blocos",
                                      format_func=lambda n: f"{n} ({n}h)", label_visibility="collapsed") or base["blocos"]
        st.markdown("**Dias de estudo**")
        dias = st.pills("Dias", list(range(7)), default=base["dias"], selection_mode="multi", key=f"{key}_dias",
                        format_func=lambda i: crono.DIAS[i], label_visibility="collapsed") or []
        st.markdown("**Dia do simulado** (fica sem bloco de teoria)")
        opts = sorted(dias) or [5]
        dia_sim = st.segmented_control("Simulado", opts, default=base["dia_sim"] if base["dia_sim"] in opts else opts[-1],
                                       key=f"{key}_sim", format_func=lambda i: crono.DIAS[i], label_visibility="collapsed")
    if len(dias) < 2:
        st.warning("Escolha pelo menos 2 dias de estudo.", icon=":material/info:")
        return None
    if st.button("Salvar e gerar o cronograma", type="primary", icon=":material/calendar_month:", key=f"{key}_go"):
        new = dict(base)
        new.update({"cargo": cargo, "prova": prova.isoformat(), "blocos": int(blocos), "dias": sorted(dias),
                    "dia_sim": dia_sim if dia_sim is not None else opts[-1]})
        return new
    return None


def replanejar(cfg: dict, plan: dict, mudancas: dict | None = None):
    """Start again from today, keeping what was already studied in phase 1 out of the new plan."""
    done = cfg.get("done", {})
    feitos = set(cfg.get("feitos_base", [])) | {s["key"] for s in plan["slots"] if s["id"] in done and s["fase"] == 1}
    new = dict(cfg)
    new.update(mudancas or {})
    new.update({"inicio": HOJE.isoformat(), "feitos_base": sorted(feitos), "done": {},
                "done_antes": cfg.get("done_antes", 0) + len(done)})
    lib.crono_save(new)


def toggle(sid: str):
    c = lib.crono_get(ss.get("store", lib.EMPTY))
    done = dict(c.get("done", {}))
    if ss.get(f"chk_{sid}"):
        done[sid] = 1
    else:
        done.pop(sid, None)
    lib.crono_save({**c, "done": done})


def treinar(s: dict):
    cargo = s.get("cargo_sim") or cfg["cargo"]
    if s["tipo"] == "Simulado":
        ss["preset"] = {"modo": s["modo"], "cargo": cargo, "qtd": s.get("qtd", "Todas")}
    elif s.get("modo") == "Meus erros":
        ss["preset"] = {"modo": "Meus erros", "cargo": cargo}
    else:
        ss["preset"] = {"modo": "Por assunto", "cargo": cargo, "assuntos": [f"{s['disciplina']} · {a}" for a in s["assuntos"]]}
    st.switch_page("views/simulado.py")


def slot_row(s: dict, key: str, show_date: bool = False):
    c1, c2 = st.columns([5, 1.6], vertical_alignment="center")
    with c1:
        st.checkbox(f"**{s['titulo']}**", value=s["id"] in done, key=f"chk_{s['id']}", on_change=toggle, args=(s["id"],))
        meta = [f"<span class='pill' style='background:{crono.TIPO_COR[s['tipo']]}1a;color:{crono.TIPO_COR[s['tipo']]}'>{s['tipo']}</span>"]
        if show_date:
            meta.append(f"<span class='pill r'>{crono.DIAS[s['data'].weekday()]} {ddmm(s['data'])}</span>")
        if s["disciplina"]:
            meta.append(f"<span class='pill g'>{s['disciplina']}</span>")
        st.markdown("".join(meta) + f"<div class='card-sub' style='margin-top:4px'>{s['detalhe']} · {s['minutos']} min</div>",
                    unsafe_allow_html=True)
    with c2:
        if s["tipo"] != "Véspera":
            label = "Fazer simulado" if s["tipo"] == "Simulado" else ("Refazer erros" if s.get("modo") == "Meus erros" else "Questões")
            if st.button(label, key=f"go_{key}_{s['id']}", width="stretch", icon=":material/play_arrow:"):
                treinar(s)
        if s["tipo"] == "Estudo" and s["assuntos"]:
            st.markdown(f"<div style='text-align:center'><a href='{lib.youtube(s['assuntos'][0], s['disciplina'])}' target='_blank' "
                        f"style='font-size:.8rem;font-weight:700;color:{lib.BLUE};text-decoration:none'>▶ Aulas</a></div>",
                        unsafe_allow_html=True)


# ================================================================ first run
if not cfg:
    lib.hero("Cronograma de estudos", "Um plano dia a dia, montado pelo peso de cada assunto na prova FGV 2022. Configure uma vez e siga.")
    with lib.card("crono_novo"):
        lib.card_title("Monte o seu cronograma", "Responda 4 coisas. O plano é dividido em Base, Aprofundar e Reta final.")
        new = config_ui(crono.default_cfg(HOJE), "novo")
        if new:
            new["inicio"] = HOJE.isoformat()
            lib.crono_save(new)
            st.rerun()
    st.stop()

# ================================================================ plan
plan = crono.gerar(cfg, data.get("qstats", {}))
slots = plan["slots"]
done = cfg.get("done", {})
by_day = defaultdict(list)
for s in slots:
    by_day[s["data"]].append(s)
prova = date.fromisoformat(cfg["prova"])
hoje_slots = by_day.get(HOJE, [])
atrasados = [s for s in slots if s["data"] < HOJE and s["id"] not in done]
fase_hoje = next((f for f in plan["fases"] if f["ini"] <= HOJE <= f["fim"]), plan["fases"][0] if plan["fases"] else None)
n_done = sum(1 for s in slots if s["id"] in done)
horas_sem = sum(s["minutos"] for s in slots) / 60 / max(1, (prova - date.fromisoformat(cfg["inicio"])).days / 7)

top_l, top_r = st.columns([3, 2], vertical_alignment="bottom")
with top_l:
    lib.hero("Cronograma de estudos",
             f"{lib.CARGO_SHORT.get(lib.PICK[cfg['cargo']][0]) if cfg['cargo'] != 'Os dois' else 'Investigador + Perito Química'} · "
             f"prova em {prova:%d/%m/%Y} · {cfg['blocos']} bloco(s) por dia · simulado {crono.DIAS_LONGO[cfg['dia_sim']]}")

lib.kpis([
    ("Faltam", f"{(prova - HOJE).days} dias", f"{(prova - HOJE).days // 7} semanas até a prova", lib.NAVY),
    ("Fase atual", fase_hoje["nome"] if fase_hoje else "—", f"até {ddmm(fase_hoje['fim'])}" if fase_hoje else "", lib.BLUE),
    ("Blocos feitos", f"{n_done} / {len(slots)}", f"{n_done / len(slots) * 100:.0f}% do plano" if slots else "", lib.GREEN),
    ("Atrasados", f"{len(atrasados)}", "dá para replanejar abaixo" if atrasados else "tudo em dia", lib.RED if atrasados else lib.GREEN),
    ("Carga média", f"{horas_sem:.0f}h / semana", "estudo + simulados", lib.NAVY),
])
if plan["cortados"]:
    st.warning(f"O tempo até a prova não cobre todos os assuntos: {plan['cortados']} bloco(s) de assuntos que caem pouco ficaram de fora. "
               "Aumente os blocos por dia ou os dias de estudo em **Ajustar o cronograma**.", icon=":material/schedule:")

# ---------------------------------------------------------------- today + phases
c1, c2 = st.columns([1.35, 1], gap="medium")
with c1:
    with lib.card("hoje"):
        lib.card_title(f"Hoje · {crono.DIAS_LONGO[HOJE.weekday()]}, {ddmm(HOJE)}",
                       "Marque cada bloco ao terminar. Use o timer do bloco no Painel para seguir as 5 etapas.")
        if hoje_slots:
            for s in hoje_slots:
                slot_row(s, "hoje")
        else:
            prox = next((d for d in sorted(by_day) if d > HOJE), None)
            st.info("Hoje é dia de descanso. Descansar também faz parte do plano."
                    + (f" Próximo estudo: {crono.DIAS_LONGO[prox.weekday()]}, {ddmm(prox)}." if prox else ""), icon=":material/bedtime:")
        if atrasados:
            with st.expander(f"{len(atrasados)} bloco(s) atrasado(s)", icon=":material/history:"):
                st.caption("Marque os que você fez em outro dia. Se ficou muita coisa para trás, replaneje: o cronograma recomeça hoje, "
                           "sem repetir os assuntos da Base que você já marcou.")
                for s in atrasados[-12:]:
                    slot_row(s, "atr", show_date=True)
                if st.button("Replanejar a partir de hoje", icon=":material/refresh:", type="primary"):
                    replanejar(cfg, plan)
                    st.rerun()
with c2:
    with lib.card("fases"):
        lib.card_title("As 3 fases", "Até a prova. A linha marca hoje.")
        cores = {1: lib.BLUE, 2: lib.GREEN, 3: lib.NAVY}
        fig = go.Figure()
        for f in plan["fases"]:
            dur = (f["fim"] - f["ini"]).days + 1
            fig.add_trace(go.Bar(y=[f["nome"]], x=[dur * 86400000], base=[f["ini"].isoformat()], orientation="h", width=0.55,
                                 marker=dict(color=cores[f["fase"]], cornerradius=6),
                                 hovertemplate=f"{f['nome']}: {ddmm(f['ini'])} a {ddmm(f['fim'])} ({dur} dias)<extra></extra>"))
        fig.add_vline(x=HOJE.isoformat(), line=dict(color=lib.RED, width=2))
        fig.update_xaxes(type="date", tickformat="%d/%m", showgrid=False)
        fig.update_yaxes(autorange="reversed")
        lib.plot(lib.style(fig, 200), key="fases")
        for f in plan["fases"]:
            atual = fase_hoje and f["fase"] == fase_hoje["fase"]
            st.markdown(f"<div class='prio' style='grid-template-columns:1fr'><div class='t' style='color:{cores[f['fase']]}'>"
                        f"{f['fase']}. {f['nome']} {'· agora' if atual else ''}</div>"
                        f"<div class='d'>{ddmm(f['ini'])} a {ddmm(f['fim'])} · {f['desc']}</div></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- week view
with lib.card("semana"):
    seg_hoje = HOJE - timedelta(days=HOJE.weekday())
    ini_plan = date.fromisoformat(cfg["inicio"])
    first = ini_plan - timedelta(days=ini_plan.weekday())
    last = prova - timedelta(days=prova.weekday())
    seg = date.fromisoformat(ss["crono_seg"]) if ss.get("crono_seg") else seg_hoje
    seg = min(max(seg, first), last)
    n_sem = (seg - first).days // 7 + 1
    t1, t2 = st.columns([3, 2], vertical_alignment="center")
    with t1:
        lib.card_title(f"Semana {n_sem} · {ddmm(seg)} a {ddmm(seg + timedelta(days=6))}",
                       "Azul: assunto novo · verde: revisão · azul-marinho: simulado. Riscado = feito.")
    with t2:
        b1, b2, b3 = st.columns(3)
        if b1.button("◀", width="stretch", key="sem_prev", disabled=seg <= first):
            ss["crono_seg"] = (seg - timedelta(weeks=1)).isoformat()
            st.rerun()
        if b2.button("Hoje", width="stretch", key="sem_hoje"):
            ss.pop("crono_seg", None)
            st.rerun()
        if b3.button("▶", width="stretch", key="sem_next", disabled=seg >= last):
            ss["crono_seg"] = (seg + timedelta(weeks=1)).isoformat()
            st.rerun()
    cells = []
    for i in range(7):
        d = seg + timedelta(days=i)
        items = by_day.get(d, [])
        cls = "wkd" + (" today" if d == HOJE else "") + ("" if items else " off")
        blks = "".join(
            f"<div class='blk{' ok' if s['id'] in done else ''}' style='--c:{crono.TIPO_COR[s['tipo']]}'>"
            f"<div class='d'>{s['disciplina'] or s['tipo']}</div>{s['titulo']}</div>" for s in items)
        if d == prova:
            blks = f"<div class='blk' style='--c:{lib.RED}'><div class='d'>PROVA</div>Boa prova!</div>"
        blks = blks or "<div class='card-sub'>descanso</div>"
        cells.append(f"<div class='{cls}'><h5>{crono.DIAS[i]} {ddmm(d)}</h5>{blks}</div>")
    st.markdown(f"<div class='wk'>{''.join(cells)}</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- progress
c1, c2 = st.columns([1.4, 1], gap="medium")
with c1:
    with lib.card("prog"):
        lib.card_title("Planejado x feito", "Blocos acumulados por semana. A linha verde deve acompanhar a cinza.")
        weeks = sorted({s["data"] - timedelta(days=s["data"].weekday()) for s in slots})
        plan_acc, done_acc, xs = [], [], []
        p = f = 0
        for w in weeks:
            ws = [s for s in slots if w <= s["data"] < w + timedelta(days=7)]
            p += len(ws)
            f += sum(1 for s in ws if s["id"] in done)
            xs.append(w.isoformat())
            plan_acc.append(p)
            done_acc.append(f if w <= HOJE else None)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs, y=plan_acc, name="Planejado", mode="lines", line=dict(color="#9fb2c3", width=2, dash="dot"),
                                 hovertemplate="semana de %{x|%d/%m}: %{y} planejados<extra></extra>"))
        fig.add_trace(go.Scatter(x=xs, y=done_acc, name="Feito", mode="lines+markers", line=dict(color=lib.GREEN, width=2.5),
                                 marker=dict(size=8), hovertemplate="semana de %{x|%d/%m}: %{y} feitos<extra></extra>"))
        fig.update_xaxes(type="date", tickformat="%d/%m")
        lib.plot(lib.style(fig, 300, legend=True), key="prog")
with c2:
    with lib.card("dist"):
        lib.card_title("Onde vai o seu tempo", "Blocos de estudo e revisão por disciplina, no plano inteiro.")
        cnt = defaultdict(int)
        for s in slots:
            if s["disciplina"]:
                cnt[s["disciplina"]] += 1
        items = sorted(cnt.items(), key=lambda kv: kv[1])
        fig = go.Figure(go.Bar(x=[v for _, v in items], y=[k for k, _ in items], orientation="h", width=0.6,
                               marker=dict(color=lib.BLUE, cornerradius=4), text=[v for _, v in items], textposition="outside",
                               cliponaxis=False, textfont=dict(color=lib.TEXT), hovertemplate="%{y}: %{x} blocos<extra></extra>"))
        fig.update_xaxes(showgrid=False, showticklabels=False)
        lib.plot(lib.style(fig, 60 + 30 * len(items)), key="dist")

# ---------------------------------------------------------------- full plan, export, settings
with st.expander("Plano completo, exportar para o Calendário", icon=":material/table_view:"):
    rows = [{"Data": s["data"], "Dia": crono.DIAS[s["data"].weekday()], "Fase": crono.FASES[s["fase"]][0], "Tipo": s["tipo"],
             "Disciplina": s["disciplina"], "Bloco": s["titulo"], "Min": s["minutos"], "Feito": s["id"] in done} for s in slots]
    st.dataframe(rows, hide_index=True, width="stretch", height=380,
                 column_config={"Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY")})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter=";")
    w.writeheader()
    w.writerows(rows)
    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//estudo-pcam//cronograma//PT", "CALSCALE:GREGORIAN"]
    for d, items in sorted(by_day.items()):
        desc = "\\n".join(f"• {s['titulo']}" + (f" ({s['disciplina']})" if s["disciplina"] else "") for s in items)
        ics += ["BEGIN:VEVENT", f"UID:pcam-{d:%Y%m%d}@estudo", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                f"SUMMARY:PC-AM: {len(items)} bloco(s) · {items[0]['tipo']}", f"DESCRIPTION:{desc}", "END:VEVENT"]
    ics.append("END:VCALENDAR")
    e1, e2 = st.columns(2)
    e1.download_button("Adicionar ao Calendário do iPad (.ics)", "\r\n".join(ics), file_name="cronograma-pcam.ics",
                       mime="text/calendar", icon=":material/event:", width="stretch")
    e2.download_button("Baixar planilha (.csv)", "\ufeff" + buf.getvalue(), file_name="cronograma-pcam.csv", mime="text/csv",
                       icon=":material/download:", width="stretch")

with st.expander("Ajustar o cronograma", icon=":material/tune:"):
    st.caption("Ao salvar, o plano recomeça a partir de hoje com as novas opções. Os assuntos da Base que você já marcou não se repetem.")
    new = config_ui(cfg, "edit")
    if new:
        mud = {k: new[k] for k in ("cargo", "prova", "blocos", "dias", "dia_sim")}
        if mud.get("cargo") != cfg["cargo"]:
            lib.crono_save({**crono.default_cfg(HOJE), **mud, "inicio": HOJE.isoformat(),
                            "done_antes": cfg.get("done_antes", 0) + len(done)})
        else:
            replanejar(cfg, plan, mud)
        st.rerun()
    if st.button("Apagar o cronograma", icon=":material/delete:"):
        ss["crono_confirm"] = True
    if ss.get("crono_confirm"):
        st.warning("Isso apaga o plano e as marcações deste aparelho (questões e Caderno de Erros continuam).")
        k1, k2 = st.columns(2)
        if k1.button("Sim, apagar", type="primary"):
            ss.pop("crono_confirm")
            lib.crono_save({"apagado": True})
            st.rerun()
        if k2.button("Cancelar"):
            ss.pop("crono_confirm")
            st.rerun()
