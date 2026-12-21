from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import plotly.graph_objects as go
import streamlit as st

import conteudo
import crono
import lib

ss = st.session_state
data = lib.store()
cfg = lib.kv_get(data, "mbase")
if cfg and "blocos" not in cfg:  # erased
    cfg = None
HOJE = datetime.now(timezone(timedelta(hours=-4))).date()
BASE = conteudo.BASE
LABEL = {d: v[0] for d, v in BASE.items()}
NO_BANCO = {f"{q['disciplina']} · {q['assunto']}" for q in lib.questions()}
QCOUNT = defaultdict(int)
for q in lib.questions():
    QCOUNT[f"{q['disciplina']} · {q['assunto']}"] += 1
CICLO = {1: ("Teoria", "Estudo"), 2: ("Revisão + questões", "Revisão")}


def ddmm(d: date) -> str:
    return f"{d:%d/%m}"


# ---------------------------------------------------------------- plan generation
def gerar(cfg: dict) -> list[dict]:
    """Cycle 1: one theory block per topic. Cycle 2: one review+questions block per topic.
    Subjects are interleaved in proportion to their number of topics; the review day holds the weekly review."""
    feitos = set(cfg.get("feitos", []))
    peso = {d: len(t) for d, (_, t) in BASE.items()}
    seq = []
    for ciclo in range(1, int(cfg.get("ciclos", 2)) + 1):
        queues = {d: [t for t in tops if f"{ciclo}|{d} · {t}" not in feitos] for d, (_, tops) in BASE.items()}
        served, last = defaultdict(int), None
        while any(queues.values()):
            cand = [d for d, q in queues.items() if q]
            alt = [d for d in cand if d != last] or cand
            d = min(alt, key=lambda d: ((served[d] + 1) / peso[d], list(BASE).index(d)))
            t = queues[d].pop(0)
            served[d] += 1
            last = d
            nome, tipo = CICLO[ciclo]
            seq.append({"tipo": tipo, "ciclo": ciclo, "disciplina": d, "assunto": t, "key": f"{ciclo}|{d} · {t}",
                        "titulo": t if ciclo == 1 else f"Revisão: {t}"})
    ini = date.fromisoformat(cfg["inicio"])
    dias, dia_rev, blocos = set(cfg["dias"]), cfg["dia_rev"], int(cfg["blocos"])
    slots, i, d, semana_vazia = [], 0, ini, 0
    while i < len(seq) and d < ini + timedelta(days=3 * 366):
        day = []
        if d.weekday() in dias:
            if d.weekday() == dia_rev and d != ini:
                day.append({"tipo": "Simulado", "ciclo": 0, "disciplina": "", "assunto": "", "key": "rev",
                            "titulo": "Questões mistas das matérias da semana",
                            "detalhe": "Simulado aleatório de 20 questões e depois anote os erros no Caderno de Erros."})
                day.append({"tipo": "Revisão", "ciclo": 0, "disciplina": "", "assunto": "", "key": "revsem",
                            "titulo": "Revisão da semana: folha em branco",
                            "detalhe": "Para cada assunto da semana, escreva de memória o que lembra e confira no resumo. O que errar vai para o Caderno."})
            else:
                for _ in range(blocos):
                    if i < len(seq):
                        day.append(dict(seq[i]))
                        i += 1
        for k, s in enumerate(day):
            s["id"] = f"{d.isoformat()}#{k}"
            s["data"] = d
            s.setdefault("detalhe", crono.DETALHE["Estudo"] if s["tipo"] == "Estudo" else
                         "Releia o resumo, refaça as questões do assunto e as do Caderno de Erros, e assista a uma aula curta do ponto fraco.")
            slots.append(s)
        d += timedelta(days=1)
    return slots


def toggle(sid: str):
    c = lib.kv_get(ss.get("store", lib.EMPTY), "mbase")
    done = dict(c.get("done", {}))
    if ss.get(f"mb_chk_{sid}"):
        done[sid] = 1
    else:
        done.pop(sid, None)
    lib.kv_save("mbase", {**c, "done": done})


def config_ui(base: dict, key: str) -> dict | None:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Blocos de 60 min por dia**")
        blocos = st.segmented_control("Blocos", [1, 2, 3, 4], default=base["blocos"], key=f"{key}_bl",
                                      format_func=lambda n: f"{n} ({n}h)", label_visibility="collapsed") or base["blocos"]
        st.markdown("**Quantas passadas pelo conteúdo**")
        ciclos = st.segmented_control("Ciclos", [1, 2], default=base.get("ciclos", 2), key=f"{key}_ci",
                                      format_func=lambda n: "1 (só teoria)" if n == 1 else "2 (teoria + revisão)",
                                      label_visibility="collapsed") or 2
        st.markdown("**Começar em**")
        inicio = st.date_input("Início", value=date.fromisoformat(base["inicio"]), format="DD/MM/YYYY", key=f"{key}_ini",
                               label_visibility="collapsed")
    with c2:
        st.markdown("**Dias de estudo**")
        dias = st.pills("Dias", list(range(7)), default=base["dias"], selection_mode="multi", key=f"{key}_dias",
                        format_func=lambda i: crono.DIAS[i], label_visibility="collapsed") or []
        st.markdown("**Dia da revisão semanal** (questões mistas + revisão, sem matéria nova)")
        opts = sorted(dias) or [5]
        dia_rev = st.segmented_control("Revisão", opts, default=base["dia_rev"] if base["dia_rev"] in opts else opts[-1],
                                       key=f"{key}_rev", format_func=lambda i: crono.DIAS[i], label_visibility="collapsed")
    if len(dias) < 2:
        st.warning("Escolha pelo menos 2 dias de estudo.", icon=":material/info:")
        return None
    if st.button("Salvar e gerar o cronograma das matérias base", type="primary", icon=":material/calendar_month:", key=f"{key}_go"):
        return {**base, "blocos": int(blocos), "ciclos": int(ciclos), "inicio": inicio.isoformat(), "dias": sorted(dias),
                "dia_rev": dia_rev if dia_rev is not None else opts[-1]}
    return None


def slot_row(s: dict, key: str, done: dict, show_date: bool = False):
    cor = conteudo.BASE_COR.get(s["disciplina"], lib.NAVY)
    c1, c2 = st.columns([5, 1.7], vertical_alignment="top")
    with c1:
        st.checkbox(f"**{s['titulo']}**", value=s["id"] in done, key=f"mb_chk_{s['id']}", on_change=toggle, args=(s["id"],))
        pills = []
        if show_date:
            pills.append(f"<span class='pill r'>{crono.DIAS[s['data'].weekday()]} {ddmm(s['data'])}</span>")
        if s["disciplina"]:
            pills.append(f"<span class='pill' style='background:{cor}1a;color:{cor}'>{LABEL[s['disciplina']]}</span>")
        pills.append(f"<span class='pill g'>{s['tipo']}</span>")
        st.markdown("".join(pills) + f"<div class='card-sub' style='margin-top:4px'>{s['detalhe']}</div>", unsafe_allow_html=True)
    with c2:
        if s["assunto"]:
            k = f"{s['disciplina']} · {s['assunto']}"
            st.link_button("▶ Aulas", conteudo.yt(conteudo.termos(s["assunto"], s["disciplina"])[0]), width="stretch",
                           key=f"mb_yt_{key}_{s['id']}")
            if k in NO_BANCO and st.button(f"Questões ({QCOUNT[k]})", key=f"mb_q_{key}_{s['id']}", width="stretch"):
                ss["preset"] = {"modo": "Por assunto", "cargo": "Os dois", "assuntos": [k]}
                st.switch_page("views/simulado.py")
        elif s["tipo"] == "Simulado" and st.button("Fazer simulado", key=f"mb_s_{key}_{s['id']}", width="stretch"):
            ss["preset"] = {"modo": "Por assunto", "cargo": "Os dois", "qtd": "20",
                            "assuntos": sorted(k for k in NO_BANCO if k.split(" · ")[0] in BASE)}
            st.switch_page("views/simulado.py")
    if s["assunto"] and st.toggle("📖 Estudar o conteúdo aqui", key=f"mb_est_{key}_{s['id']}"):
        with st.container(border=True):
            conteudo.render(s["disciplina"], s["assunto"], key=f"mb_{key}_{s['id']}")


# ================================================================ page
top_l, top_r = st.columns([3, 2], vertical_alignment="bottom")
with top_l:
    lib.hero("Matérias base", "As 7 disciplinas que caem em todo concurso policial: português, constitucional, administrativo, "
                              "penal, processo penal, direitos humanos e legislação penal especial.")

tab_plan, tab_cont = st.tabs([":material/calendar_month: Meu cronograma", ":material/menu_book: Conteúdo por matéria"])

# ---------------------------------------------------------------- content tab
with tab_cont:
    n_top = sum(len(t) for _, t in BASE.values())
    st.caption(f"{n_top} tópicos. Cada um tem resumo, pegadinhas da banca, base legal e termos para buscar aulas no YouTube.")
    disc = st.segmented_control("Matéria", list(BASE), default=list(BASE)[0], format_func=lambda d: LABEL[d],
                                key="mb_disc", label_visibility="collapsed") or list(BASE)[0]
    label, tops = BASE[disc]
    with lib.card("mb_curso"):
        c1, c2 = st.columns([3, 1.3], vertical_alignment="center")
        c1.markdown(f"### {label}\n{len(tops)} tópicos, na ordem de estudo recomendada.")
        c2.link_button("▶ Cursos completos no YouTube", conteudo.yt(f"{label} para concurso policial curso completo"), width="stretch")
        for n, t in enumerate(tops, 1):
            k = f"{disc} · {t}"
            extra = f" · {QCOUNT[k]} questão(ões) na prova PC-AM 2022" if k in NO_BANCO else ""
            with st.expander(f"{n}. {t}{extra}"):
                conteudo.render(disc, t, key=f"cont_{disc}_{n}")
                if k in NO_BANCO and st.button(f"Treinar as {QCOUNT[k]} questões deste assunto", key=f"cont_q_{disc}_{n}"):
                    ss["preset"] = {"modo": "Por assunto", "cargo": "Os dois", "assuntos": [k]}
                    st.switch_page("views/simulado.py")

# ---------------------------------------------------------------- schedule tab
with tab_plan:
    if not cfg:
        with lib.card("mb_novo"):
            lib.card_title("Monte o cronograma das matérias base",
                           "Cada bloco de 60 min é um tópico. As 7 matérias se alternam ao longo da semana, e um dia fica para revisão.")
            new = config_ui({"blocos": 2, "ciclos": 2, "inicio": HOJE.isoformat(), "dias": [0, 1, 2, 3, 4, 5], "dia_rev": 5,
                             "done": {}, "feitos": [], "done_antes": 0}, "mbnovo")
            if new:
                lib.kv_save("mbase", new)
                st.rerun()
    else:
        slots = gerar(cfg)
        done = cfg.get("done", {})
        by_day = defaultdict(list)
        for s in slots:
            by_day[s["data"]].append(s)
        fim = slots[-1]["data"] if slots else HOJE
        atrasados = [s for s in slots if s["data"] < HOJE and s["id"] not in done]
        n_done = sum(1 for s in slots if s["id"] in done)
        ciclo_hoje = next((s["ciclo"] for s in slots if s["data"] >= HOJE and s["ciclo"]), 2)
        lib.kpis([
            ("Fim previsto", ddmm(fim) + f"/{fim:%y}", f"{(fim - HOJE).days // 7} semanas a partir de hoje", lib.NAVY),
            ("Passada atual", CICLO[ciclo_hoje][0], f"{cfg.get('ciclos', 2)} passada(s) no total", lib.BLUE),
            ("Blocos feitos", f"{n_done} / {len(slots)}", f"{n_done / len(slots) * 100:.0f}% do plano" if slots else "", lib.GREEN),
            ("Atrasados", f"{len(atrasados)}", "dá para replanejar" if atrasados else "tudo em dia", lib.RED if atrasados else lib.GREEN),
            ("Ritmo", f"{cfg['blocos']}h por dia", f"{len(cfg['dias'])} dias por semana", lib.NAVY),
        ])

        c1, c2 = st.columns([1.5, 1], gap="medium")
        with c1:
            with lib.card("mb_hoje"):
                lib.card_title(f"Hoje · {crono.DIAS_LONGO[HOJE.weekday()]}, {ddmm(HOJE)}",
                               "Estude pelo resumo ou pelas aulas, faça as questões e marque o bloco como feito.")
                hoje = by_day.get(HOJE, [])
                if hoje:
                    for s in hoje:
                        slot_row(s, "hoje", done)
                        st.divider()
                else:
                    prox = next((d for d in sorted(by_day) if d > HOJE), None)
                    st.info("Hoje não tem bloco das matérias base." + (f" Próximo: {crono.DIAS_LONGO[prox.weekday()]}, {ddmm(prox)}." if prox else ""),
                            icon=":material/bedtime:")
                if atrasados:
                    with st.expander(f"{len(atrasados)} bloco(s) atrasado(s)", icon=":material/history:"):
                        for s in atrasados[-10:]:
                            slot_row(s, "atr", done, show_date=True)
                        if st.button("Replanejar a partir de hoje", type="primary", icon=":material/refresh:", key="mb_replan"):
                            feitos = set(cfg.get("feitos", [])) | {s["key"] for s in slots if s["id"] in done and s["ciclo"]}
                            lib.kv_save("mbase", {**cfg, "inicio": HOJE.isoformat(), "feitos": sorted(feitos), "done": {},
                                                  "done_antes": cfg.get("done_antes", 0) + len(done)})
                            st.rerun()
        with c2:
            with lib.card("mb_prog"):
                lib.card_title("Progresso por matéria", "% dos blocos da matéria já feitos.")
                tot, fe = defaultdict(int), defaultdict(int)
                for s in slots:
                    if s["disciplina"]:
                        tot[s["disciplina"]] += 1
                        fe[s["disciplina"]] += s["id"] in done
                ds = list(BASE)[::-1]
                vals = [fe[d] / tot[d] * 100 if tot[d] else 0 for d in ds]
                fig = go.Figure(go.Bar(x=vals, y=[LABEL[d] for d in ds], orientation="h", width=0.6,
                                       marker=dict(color=lib.GREEN, cornerradius=4),
                                       text=[f"{fe[d]}/{tot[d]}" for d in ds], textposition="outside", cliponaxis=False,
                                       textfont=dict(color=lib.TEXT), hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
                fig.update_xaxes(range=[0, 115], ticksuffix="%", showgrid=False)
                lib.plot(lib.style(fig, 300), key="mb_progfig")
                st.markdown("<div class='card-sub'>Ordem das matérias: o plano alterna as 7 todos os dias, "
                            "dando mais blocos às que têm mais tópicos (Penal e Processo Penal).</div>", unsafe_allow_html=True)

        with lib.card("mb_semana"):
            seg_hoje = HOJE - timedelta(days=HOJE.weekday())
            first = date.fromisoformat(cfg["inicio"]) - timedelta(days=date.fromisoformat(cfg["inicio"]).weekday())
            last = fim - timedelta(days=fim.weekday())
            seg = date.fromisoformat(ss["mb_seg"]) if ss.get("mb_seg") else seg_hoje
            seg = min(max(seg, first), last)
            t1, t2 = st.columns([3, 2], vertical_alignment="center")
            with t1:
                lib.card_title(f"Semana {(seg - first).days // 7 + 1} · {ddmm(seg)} a {ddmm(seg + timedelta(days=6))}",
                               "Cada cor é uma matéria. Riscado = feito.")
            with t2:
                b1, b2, b3 = st.columns(3)
                if b1.button("◀", width="stretch", key="mb_prev", disabled=seg <= first):
                    ss["mb_seg"] = (seg - timedelta(weeks=1)).isoformat()
                    st.rerun()
                if b2.button("Hoje", width="stretch", key="mb_today"):
                    ss.pop("mb_seg", None)
                    st.rerun()
                if b3.button("▶", width="stretch", key="mb_next", disabled=seg >= last):
                    ss["mb_seg"] = (seg + timedelta(weeks=1)).isoformat()
                    st.rerun()
            cells = []
            for i in range(7):
                d = seg + timedelta(days=i)
                items = by_day.get(d, [])
                cls = "wkd" + (" today" if d == HOJE else "") + ("" if items else " off")
                blks = "".join(
                    f"<div class='blk{' ok' if s['id'] in done else ''}' style='--c:{conteudo.BASE_COR.get(s['disciplina'], lib.NAVY)}'>"
                    f"<div class='d'>{LABEL.get(s['disciplina'], s['tipo'])}</div>{s['titulo']}</div>" for s in items)
                blks = blks or "<div class='card-sub'>descanso</div>"
                cells.append(f"<div class='{cls}'><h5>{crono.DIAS[i]} {ddmm(d)}</h5>{blks}</div>")
            st.markdown(f"<div class='wk'>{''.join(cells)}</div>", unsafe_allow_html=True)

        with st.expander("Plano completo", icon=":material/table_view:"):
            rows = [{"Data": s["data"], "Dia": crono.DIAS[s["data"].weekday()], "Matéria": LABEL.get(s["disciplina"], "—"),
                     "Bloco": s["titulo"], "Tipo": s["tipo"], "Feito": s["id"] in done} for s in slots]
            st.dataframe(rows, hide_index=True, width="stretch", height=380,
                         column_config={"Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY")})
            ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//estudo-pcam//materias-base//PT", "CALSCALE:GREGORIAN"]
            for d, items in sorted(by_day.items()):
                desc = "\\n".join(f"• {LABEL.get(s['disciplina'], s['tipo'])}: {s['titulo']}" for s in items)
                ics += ["BEGIN:VEVENT", f"UID:pcam-mb-{d:%Y%m%d}@estudo", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                        f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                        f"SUMMARY:Matérias base: {len(items)} bloco(s)", f"DESCRIPTION:{desc}", "END:VEVENT"]
            ics.append("END:VCALENDAR")
            st.download_button("Adicionar ao Calendário do iPad (.ics)", "\r\n".join(ics), file_name="materias-base.ics",
                               mime="text/calendar", icon=":material/event:")

        with st.expander("Ajustar o cronograma", icon=":material/tune:"):
            st.caption("Ao salvar, o plano recomeça na data escolhida. Os tópicos que você já marcou como feitos não se repetem.")
            new = config_ui(cfg, "mbedit")
            if new:
                feitos = set(cfg.get("feitos", [])) | {s["key"] for s in slots if s["id"] in done and s["ciclo"]}
                lib.kv_save("mbase", {**new, "feitos": sorted(feitos), "done": {}, "done_antes": cfg.get("done_antes", 0) + len(done)})
                st.rerun()
            if st.button("Apagar este cronograma", icon=":material/delete:", key="mb_del"):
                ss["mb_confirm"] = True
            if ss.get("mb_confirm"):
                st.warning("Isso apaga o plano e as marcações das matérias base neste aparelho.")
                k1, k2 = st.columns(2)
                if k1.button("Sim, apagar", type="primary", key="mb_del_ok"):
                    ss.pop("mb_confirm")
                    lib.kv_save("mbase", {"apagado": True})
                    st.rerun()
                if k2.button("Cancelar", key="mb_del_no"):
                    ss.pop("mb_confirm")
                    st.rerun()
