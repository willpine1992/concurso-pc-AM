import random

import plotly.graph_objects as go
import streamlit as st

import conteudo
import lib

ss = st.session_state
data = lib.store()
byid = lib.by_id()
MODOS = ["Prova completa", "Por assunto", "Aleatório", "Meus erros"]
L5 = "ABCDE"


def disc_order(q):
    """Position of the question's discipline inside its own exam, so 'blocos' mirrors the real booklet."""
    first = {}
    for x in lib.questions([q["cargo"]]):
        first.setdefault(x["disciplina"], x["n"])
    return first[q["disciplina"]]


def start(qs, modo, cargo_label, corr, limit):
    sid = lib.new_sid()
    ss["sim"] = {"sid": sid, "questoes": qs, "modo": modo, "cargo": cargo_label, "corr": corr, "limit": limit}
    ss.pop("result", None)
    st.rerun()


# ================================================================ RESULT
if ss.get("result"):
    r = ss["result"]
    qs = [byid[i] for i in r["ids"] if i in byid]
    ans = r.get("answers", {})
    graded = [q for q in qs if not q["anulada"]]
    ok = [q for q in graded if ans.get(q["id"]) == q["gabarito"]]
    blank = [q for q in graded if not ans.get(q["id"])]
    wrong = [q for q in graded if ans.get(q["id"]) and ans.get(q["id"]) != q["gabarito"]]
    pct = len(ok) / len(graded) * 100 if graded else 0

    lib.hero("Resultado do simulado", f"{r.get('modo')} · {lib.CARGO_SHORT.get(r.get('cargo'), r.get('cargo'))} · {r.get('minutos')} min")
    full = r.get("modo") == "Prova completa"
    aprov = len(ok) >= lib.NOTA_CORTE
    lib.kpis([
        ("Acerto", f"{pct:.0f}%", "corte: 60%", lib.GREEN if pct >= 60 else lib.RED),
        ("Acertos", f"{len(ok)}", f"de {len(graded)} válidas", lib.GREEN),
        ("Erros", f"{len(wrong)}", "foram para o Caderno de Erros", lib.RED),
        ("Em branco", f"{len(blank)}", "também contam como erro", lib.NAVY),
        ("Na prova real" if full else "Tempo", ("Passaria ✓" if aprov else "Abaixo do corte") if full else f"{r.get('minutos')} min",
         f"{len(ok)} de 80, precisa de {lib.NOTA_CORTE}" if full else f"{r.get('minutos', 0) * 60 / max(1, len(qs)):.0f} s por questão",
         (lib.GREEN if aprov else lib.RED) if full else lib.BLUE),
    ])

    c1, c2 = st.columns([1.1, 1], gap="medium")
    with c1:
        with lib.card("res_disc"):
            lib.card_title("Acerto por disciplina", "Marcas: 60% (corte) e 80% (dominado).")
            agg = {}
            for q in graded:
                a = agg.setdefault(q["disciplina"], [0, 0])
                a[1] += 1
                a[0] += ans.get(q["id"]) == q["gabarito"]
            items = sorted(agg.items(), key=lambda kv: kv[1][0] / kv[1][1])
            vals = [v[0] / v[1] * 100 for _, v in items]
            fig = go.Figure(go.Bar(x=vals, y=[k for k, _ in items], orientation="h",
                                   marker=dict(color=[lib.GREEN if v >= 80 else lib.BLUE for v in vals], cornerradius=4),
                                   text=[f"{v:.0f}%  ({items[i][1][0]}/{items[i][1][1]})" for i, v in enumerate(vals)],
                                   textposition="outside", cliponaxis=False, textfont=dict(color=lib.TEXT),
                                   hovertemplate="%{y}: %{x:.0f}%<extra></extra>", width=0.6))
            fig.add_vline(x=60, line=dict(color=lib.MUTED, width=1.2, dash="dot"))
            fig.add_vline(x=80, line=dict(color=lib.GREEN, width=1.2, dash="dot"))
            fig.update_xaxes(range=[0, 120], ticksuffix="%", showgrid=False)
            lib.plot(lib.style(fig, 70 + 40 * len(items)), key="resbar")
    with c2:
        with lib.card("res_next"):
            lib.card_title("Próximos passos")
            fracos = [k for k, v in items if v[0] / v[1] < 0.6]
            if fracos:
                st.markdown("Abaixo de 60%: " + ", ".join(f"**{d}**" for d in fracos) + ". Faça um bloco de 60 minutos começando por elas.")
            else:
                st.markdown("Todas as disciplinas ficaram acima do corte de 60%. Mantenha o ritmo.")
            st.markdown("Escreva em uma linha, no **Caderno de Erros**, o erro e a correção de cada questão que você errou.")
            b1, b2 = st.columns(2)
            if b1.button("Novo simulado", type="primary", width="stretch"):
                ss.pop("result")
                st.rerun()
            if b2.button("Refazer os erros", width="stretch", disabled=not (wrong or blank)):
                redo = [byid[q["id"]] for q in wrong + blank]
                random.shuffle(redo)
                start(redo, "Meus erros", r.get("cargo"), "imediata", 0)
            st.page_link("views/caderno.py", label="Abrir o Caderno de Erros", icon=":material/edit_note:")

    with lib.card("res_list"):
        lib.card_title("Correção questão a questão", "Escolha o que ver. Em cada questão, abra o resumo do assunto e as vídeo-aulas.")
        anul = [q for q in qs if q["anulada"]]
        grupos = {f"Errei ({len(wrong)})": wrong, f"Em branco ({len(blank)})": blank, f"Acertei ({len(ok)})": ok,
                  f"Todas ({len(qs)})": qs}
        if anul:
            grupos[f"Anuladas ({len(anul)})"] = anul
        default = next(iter(grupos)) if wrong else (f"Em branco ({len(blank)})" if blank else f"Acertei ({len(ok)})")
        escolha = st.segmented_control("Mostrar", list(grupos), default=default, key=f"res_filtro_{r.get('key', '')}",
                                       label_visibility="collapsed") or default
        lista = grupos[escolha]
        if not lista:
            st.caption("Nenhuma questão neste grupo.")
        for q in lista:
            my = ans.get(q["id"])
            tag = "anulada" if q["anulada"] else ("✓ certa" if my == q["gabarito"] else ("✕ errada" if my else "em branco"))
            with st.expander(f"{tag} · Q{q['n']} · {q['disciplina']} · {q['assunto']}"):
                st.markdown(q["enunciado"].replace("\n", "  \n"))
                for i, a in enumerate(q["alternativas"]):
                    L = L5[i]
                    if L == q["gabarito"]:
                        st.markdown(f":green[**({L}) {a}**]")
                    elif L == my:
                        st.markdown(f":red[~~({L}) {a}~~]")
                    else:
                        st.markdown(f"({L}) {a}")
                st.caption(f"Sua resposta: {my or '—'} · Gabarito: {q['gabarito'] or 'anulada'} · "
                           f"[prova original, p. {q['pagina']}](/app/static/{q['pdf']}#page={q['pagina']})")
                if st.toggle("📖 Estudar este assunto", key=f"est_{r.get('key', '')}_{q['id']}"):
                    conteudo.render(q["disciplina"], q["assunto"], key=f"r_{q['id']}")
    st.stop()

# ================================================================ EXAM IN PROGRESS
if ss.get("sim"):
    sim = ss["sim"]
    h1, h2 = st.columns([4, 1], vertical_alignment="center")
    h1.markdown(f"<span class='pill'>{sim['modo']}</span><span class='pill g'>{lib.CARGO_SHORT.get(sim['cargo'], sim['cargo'])}</span>"
                f"<span class='pill'>{'correção na hora' if sim['corr'] == 'imediata' else 'correção no final'}</span>",
                unsafe_allow_html=True)
    if h2.button("Abandonar", icon=":material/close:", width="stretch"):
        ss.pop("sim")
        ss["clear_session"] = True
        st.rerun()
    v = lib.component("simulado", key=f"sim_{sim['sid']}", sid=sim["sid"], questoes=sim["questoes"], modo=sim["modo"],
                      cargo=sim["cargo"], corr=sim["corr"], limit_min=sim["limit"], estudo=conteudo.pacote(sim["questoes"]))
    if isinstance(v, dict) and v.get("type") == "result" and v.get("key") == sim["sid"]:
        ss["result"] = v
        ss.pop("sim")
        st.rerun()
    st.stop()

# ================================================================ SETUP
lib.hero("Simulado", "Questões reais da FGV 2022 com cronômetro, cartão-resposta e marcação. O progresso fica salvo neste iPad.")

pre = ss.pop("preset", None)
if pre:
    ss["sim_modo"] = pre.get("modo", "Por assunto")
    ss["sim_cargo"] = pre.get("cargo", "Os dois")
    ss["sim_assuntos_pending"] = pre.get("assuntos", [])
    ss["sim_qtd"] = pre.get("qtd", "Todas")

sess = data.get("sessao")
if sess and not sess.get("finished") and sess.get("ids"):
    with lib.card("resume"):
        a = len(sess.get("answers", {}))
        c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="center")
        c1.markdown(f"**Simulado em andamento** · {sess.get('modo')} · {a} de {len(sess['ids'])} respondidas")
        if c2.button("Continuar", type="primary", width="stretch"):
            ss["sim"] = {"sid": sess["key"], "questoes": [byid[i] for i in sess["ids"] if i in byid], "modo": sess.get("modo"),
                         "cargo": sess.get("cargo"), "corr": sess.get("corr", "final"), "limit": sess.get("limitMin", 0)}
            st.rerun()
        if c3.button("Descartar", width="stretch"):
            ss["clear_session"] = True
            st.rerun()

with lib.card("setup"):
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Cargo**")
        if ss.get("sim_cargo") not in lib.PICK:
            ss["sim_cargo"] = ss.get("cargo_global", "Investigador") if ss.get("cargo_global") in lib.PICK else "Investigador"
        cargo_label = st.segmented_control("Cargo", list(lib.PICK), key="sim_cargo", label_visibility="collapsed") or "Investigador"
        cargos = lib.PICK[cargo_label]
        st.markdown("**Tipo de simulado**")
        if ss.get("sim_modo") not in MODOS:
            ss["sim_modo"] = "Prova completa"
        modo = st.segmented_control("Tipo", MODOS, key="sim_modo", label_visibility="collapsed") or "Prova completa"
        hint = {
            "Prova completa": "As 80 questões na ordem original, com as 4h30 da prova em contagem regressiva.",
            "Por assunto": "Escolha os assuntos ao lado. Ideal para os 10 e 15 minutos de questões do bloco de estudo.",
            "Aleatório": "Questões sorteadas de todas as disciplinas do cargo.",
            "Meus erros": "Só as questões que estão no seu Caderno de Erros.",
        }[modo]
        st.caption(hint)
        st.markdown("**Correção**")
        corr = st.segmented_control("Correção", ["No final (como na prova)", "Na hora (treino)"], key="sim_corr",
                                    default="No final (como na prova)", label_visibility="collapsed") or "No final (como na prova)"
        sem_anul = st.toggle("Deixar de fora as questões anuladas", value=True)

    pool = [q for q in lib.questions(cargos) if not (sem_anul and q["anulada"])]
    with c2:
        if modo == "Por assunto":
            st.markdown("**Assuntos**")
            opts = []
            for r in lib.topic_table(cargos, data.get("qstats", {})):
                opts.append(f"{r['disciplina']} · {r['assunto']}")
            counts = {}
            for q in pool:
                k = f"{q['disciplina']} · {q['assunto']}"
                counts[k] = counts.get(k, 0) + 1
            if "sim_assuntos_pending" in ss:
                ss["sim_assuntos"] = [o for o in ss.pop("sim_assuntos_pending") if o in opts]
            dpick = st.pills("Atalho: disciplina inteira", sorted({o.split(' · ')[0] for o in opts}), selection_mode="multi", key="sim_dpick")
            chosen = st.multiselect("Assuntos", opts, key="sim_assuntos", format_func=lambda o: f"{o}  ({counts.get(o, 0)})",
                                    placeholder="Escolha um ou mais assuntos", label_visibility="collapsed")
            keys = set(chosen) | {o for o in opts if o.split(" · ")[0] in (dpick or [])}
            pool = [q for q in pool if f"{q['disciplina']} · {q['assunto']}" in keys]
        if modo == "Meus erros":
            errs = data.get("erros", {})
            pool = [q for q in pool if q["id"] in errs]
        if modo != "Prova completa":
            st.markdown("**Ordem**")
            ordem = st.segmented_control("Ordem", ["Em blocos por disciplina", "Embaralhada"], key="sim_ordem",
                                         default="Em blocos por disciplina", label_visibility="collapsed") or "Em blocos por disciplina"
            st.markdown("**Quantidade**")
            if ss.get("sim_qtd") not in ["10", "20", "30", "40", "60", "80", "Todas"]:
                ss["sim_qtd"] = "20"
            qtd = st.select_slider("Quantidade", ["10", "20", "30", "40", "60", "80", "Todas"], key="sim_qtd",
                                   label_visibility="collapsed")
            cron = st.toggle("Cronômetro regressivo (3 min por questão, como na prova)", value=False)

    # ----- build the list
    problem = None
    if modo == "Prova completa":
        if len(cargos) != 1:
            problem = "Para a prova completa, escolha um cargo só: Investigador ou Perito Química."
        sel = sorted(pool, key=lambda q: q["n"])
        limit = lib.EDITAL[cargos[0]]["minutos"] if len(cargos) == 1 else 0
    else:
        n = len(pool) if qtd == "Todas" else int(qtd)
        sel = random.sample(pool, min(n, len(pool)))
        if ordem == "Em blocos por disciplina":
            sel.sort(key=lambda q: (disc_order(q), q["cargo"], q["n"]))
        limit = round(len(sel) * 3.375) if cron else 0  # 270 min / 80 questions
    if not sel and not problem:
        problem = {"Por assunto": "Escolha pelo menos um assunto.", "Meus erros": "Seu Caderno de Erros está vazio para este cargo."}.get(modo, "Nenhuma questão disponível.")

    st.divider()
    b1, b2 = st.columns([1, 3], vertical_alignment="center")
    with b1:
        go_btn = st.button("Começar simulado", type="primary", width="stretch", disabled=bool(problem), icon=":material/play_arrow:")
    with b2:
        if problem:
            st.warning(problem, icon=":material/info:")
        else:
            st.markdown(f"**{len(sel)} questões**" + (f" · tempo: {limit // 60}h{limit % 60:02d}" if limit else " · cronômetro progressivo"))
    if go_btn and not problem:
        start(sel, modo, cargos[0] if len(cargos) == 1 else "Os dois",
              "imediata" if corr.startswith("Na hora") else "final", limit)
