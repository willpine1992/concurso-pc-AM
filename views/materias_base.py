from collections import defaultdict

import plotly.graph_objects as go
import streamlit as st

import conteudo
import crono
import lib

ss = st.session_state
data = lib.store()


def carregar(d: dict) -> dict | None:
    c = lib.kv_get(d, "mbase")
    if not c or "ciclos" not in c:  # none or erased
        return None
    if "rev_cada" not in c:  # old date-based plan: keep the topics already done, drop date-keyed marks
        c = {"ciclos": c["ciclos"], "rev_cada": 10, "done": {}, "feitos": c.get("feitos", []),
             "done_antes": c.get("done_antes", 0) + len(c.get("done", {}))}
    return c


cfg = carregar(data)
REV_CADA = [6, 10, 14]
BASE = conteudo.BASE
LABEL = {d: v[0] for d, v in BASE.items()}
NO_BANCO = {f"{q['disciplina']} · {q['assunto']}" for q in lib.questions()}
QCOUNT = defaultdict(int)
for q in lib.questions():
    QCOUNT[f"{q['disciplina']} · {q['assunto']}"] += 1
CICLO = {1: ("Teoria", "Estudo"), 2: ("Revisão + questões", "Revisão")}


# ---------------------------------------------------------------- plan generation
def gerar(cfg: dict) -> list[dict]:
    """Numbered blocks, no dates. Cycle 1: one theory block per topic. Cycle 2: one review+questions block per topic.
    Subjects are interleaved in proportion to their number of topics; a mixed-questions + review pair every `rev_cada` blocks."""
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
    out, n_est = [], 0
    for u in seq:
        out.append(u)
        n_est += 1
        if n_est % int(cfg.get("rev_cada", 10)) == 0 or n_est == len(seq):
            out.append({"tipo": "Simulado", "ciclo": 0, "disciplina": "", "assunto": "", "key": "rev",
                        "titulo": "Questões mistas das matérias base",
                        "detalhe": "Simulado de 20 questões das matérias base e depois anote os erros no Caderno de Erros."})
            out.append({"tipo": "Revisão", "ciclo": 0, "disciplina": "", "assunto": "", "key": "revsem",
                        "titulo": "Revisão: folha em branco",
                        "detalhe": "Para cada assunto dos últimos blocos, escreva de memória o que lembra e confira no resumo. O que errar vai para o Caderno."})
    for n, u in enumerate(out, 1):
        u["n"] = n
        u["id"] = f"b{n}"
        u.setdefault("detalhe", crono.DETALHE["Estudo"] if u["tipo"] == "Estudo" else
                     "Releia o resumo, refaça as questões do assunto e as do Caderno de Erros, e assista a uma aula curta do ponto fraco.")
    return out


def toggle(sid: str, titulo: str):
    c = carregar(ss.get("store", lib.EMPTY))
    done = dict(c.get("done", {}))
    if ss.get(f"mb_chk_{sid}"):
        done[sid] = titulo
    else:
        done.pop(sid, None)
    lib.kv_save("mbase", {**c, "done": done})


def config_ui(base: dict, key: str) -> dict | None:
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Quantas passadas pelo conteúdo**")
        ciclos = st.segmented_control("Ciclos", [1, 2], default=base.get("ciclos", 2), key=f"{key}_ci",
                                      format_func=lambda n: "1 (só teoria)" if n == 1 else "2 (teoria + revisão)",
                                      label_visibility="collapsed") or 2
    with c2:
        st.markdown("**Questões mistas + revisão a cada**")
        rev = st.segmented_control("Revisão", REV_CADA, default=base.get("rev_cada", 10), key=f"{key}_rev",
                                   format_func=lambda n: f"{n} blocos", label_visibility="collapsed") or 10
    n = sum(len(t) for _, t in BASE.values()) * ciclos
    st.caption(f"{n} blocos de matéria + as revisões, em ordem e sem datas: sempre que sentar para estudar, faça o próximo. "
               f"Como referência, a 2 blocos por dia, 6 dias por semana, são cerca de {n / 12:.0f} semanas.")
    if st.button("Salvar e gerar o cronograma das matérias base", type="primary", icon=":material/format_list_numbered:", key=f"{key}_go"):
        return {**base, "ciclos": int(ciclos), "rev_cada": int(rev)}
    return None


def slot_row(s: dict, key: str, done: dict):
    cor = conteudo.BASE_COR.get(s["disciplina"], lib.NAVY)
    c1, c2 = st.columns([5, 1.7], vertical_alignment="top")
    with c1:
        st.checkbox(f"**#{s['n']} · {s['titulo']}**", value=s["id"] in done, key=f"mb_chk_{s['id']}", on_change=toggle,
                    args=(s["id"], s["titulo"]))
        pills = []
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
                           "Uma trilha de blocos de 60 min, um tópico por bloco. As 7 matérias se alternam, sem datas.")
            new = config_ui({"ciclos": 2, "rev_cada": 10, "done": {}, "feitos": [], "done_antes": 0}, "mbnovo")
            if new:
                lib.kv_save("mbase", new)
                st.rerun()
    else:
        slots = gerar(cfg)
        done = cfg.get("done", {})
        pend = [s for s in slots if s["id"] not in done]
        ult = max((s["n"] for s in slots if s["id"] in done), default=0)
        nxt = next((s for s in pend if s["n"] > ult), pend[0] if pend else None)
        pulados = [s for s in pend if s["n"] < ult]
        n_done = len(slots) - len(pend)
        ciclo_at = next((s["ciclo"] for s in slots if nxt and s["n"] >= nxt["n"] and s["ciclo"]), int(cfg.get("ciclos", 2)))
        lib.kpis([
            ("Próximo bloco", f"#{nxt['n']}" if nxt else "fim", LABEL.get(nxt["disciplina"], nxt["tipo"]) if nxt else "trilha concluída", lib.NAVY),
            ("Passada atual", CICLO[ciclo_at][0], f"{cfg.get('ciclos', 2)} passada(s) no total", lib.BLUE),
            ("Blocos feitos", f"{n_done} / {len(slots)}", f"{n_done / len(slots) * 100:.0f}% da trilha" if slots else "", lib.GREEN),
            ("Pulados", f"{len(pulados)}", "ficaram para trás na ordem" if pulados else "nenhum", lib.RED if pulados else lib.GREEN),
            ("Falta", f"{len(pend)}h", f"{len(pend)} blocos de 60 min", lib.NAVY),
        ])

        c1, c2 = st.columns([1.5, 1], gap="medium")
        with c1:
            with lib.card("mb_hoje"):
                lib.card_title("Próximos blocos", "Estude pelo resumo ou pelas aulas, faça as questões e marque o bloco como feito.")
                if pend:
                    for s in [s for s in pend if s["n"] > ult][:3] or pend[:3]:
                        slot_row(s, "prox", done)
                        st.divider()
                else:
                    st.success("Você terminou a trilha das matérias base.", icon=":material/celebration:")
                if pulados:
                    with st.expander(f"{len(pulados)} bloco(s) pulado(s)", icon=":material/history:"):
                        st.caption("Ficaram para trás na ordem. Faça quando puder ou marque se já fez.")
                        for s in pulados[:10]:
                            slot_row(s, "pul", done)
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
                st.markdown("<div class='card-sub'>O plano alterna as 7 matérias bloco a bloco, "
                            "dando mais blocos às que têm mais tópicos (Penal e Processo Penal).</div>", unsafe_allow_html=True)

        with lib.card("mb_semana"):
            lib.seq_page(slots, done, "mb_pag", lambda s: conteudo.BASE_COR.get(s["disciplina"], lib.NAVY),
                         lambda s: LABEL.get(s["disciplina"], s["tipo"]))

        with st.expander("Plano completo", icon=":material/table_view:"):
            rows = [{"#": s["n"], "Matéria": LABEL.get(s["disciplina"], "—"), "Bloco": s["titulo"], "Tipo": s["tipo"],
                     "Feito": s["id"] in done} for s in slots]
            st.dataframe(rows, hide_index=True, width="stretch", height=380)

        with st.expander("Ajustar o cronograma", icon=":material/tune:"):
            st.caption("Ao salvar, a trilha é refeita. Os tópicos que você já marcou como feitos não se repetem.")
            new = config_ui(cfg, "mbedit")
            if new:
                feitos = set(cfg.get("feitos", [])) | {s["key"] for s in slots if s["id"] in done and s["ciclo"]}
                lib.kv_save("mbase", {**new, "feitos": sorted(feitos), "done": {}, "done_antes": cfg.get("done_antes", 0) + len(done)})
                ss.pop("mb_pag", None)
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
