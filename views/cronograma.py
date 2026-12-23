import csv
import io
from collections import defaultdict

import plotly.graph_objects as go
import streamlit as st

import crono
import lib

ss = st.session_state
data = lib.store()
cfg = crono.migrar(lib.crono_get(data))


def config_ui(base: dict, key: str) -> dict | None:
    """Settings form. Returns the new settings when the user saves."""
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**Cargo**")
        cargo = st.segmented_control("Cargo", list(lib.PICK), default=base["cargo"], key=f"{key}_cargo",
                                     label_visibility="collapsed") or base["cargo"]
        st.markdown("**Simulado a cada**")
        sim_cada = st.segmented_control("Simulado", crono.SIM_CADA, default=base.get("sim_cada", 10), key=f"{key}_sim",
                                        format_func=lambda n: f"{n} blocos", label_visibility="collapsed") or 10
        st.caption("Depois de cada simulado vem um bloco de Caderno de Erros.")
    with c2:
        st.markdown("**Tamanho do plano** (blocos de estudo de 60 min)")
        tamanho = st.segmented_control("Tamanho", list(crono.TAMANHOS), default=base.get("tamanho", 200), key=f"{key}_tam",
                                       format_func=lambda n: crono.TAMANHOS[n], label_visibility="collapsed") or 200
        st.caption(f"Não depende de data: você faz o próximo bloco sempre que sentar para estudar. "
                   f"Como referência, {tamanho} blocos a 2 por dia, 6 dias por semana, dão cerca de "
                   f"{tamanho / 12:.0f} semanas.")
    if st.button("Salvar e gerar o cronograma", type="primary", icon=":material/format_list_numbered:", key=f"{key}_go"):
        return {**base, "cargo": cargo, "tamanho": int(tamanho), "sim_cada": int(sim_cada)}
    return None


def toggle(sid: str, titulo: str):
    c = crono.migrar(lib.crono_get(ss.get("store", lib.EMPTY)))
    done = dict(c.get("done", {}))
    if ss.get(f"chk_{sid}"):
        done[sid] = titulo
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


def slot_row(s: dict, key: str):
    c1, c2 = st.columns([5, 1.6], vertical_alignment="center")
    with c1:
        st.checkbox(f"**#{s['n']} · {s['titulo']}**", value=s["id"] in done, key=f"chk_{s['id']}", on_change=toggle,
                    args=(s["id"], s["titulo"]))
        meta = [f"<span class='pill' style='background:{crono.TIPO_COR[s['tipo']]}1a;color:{crono.TIPO_COR[s['tipo']]}'>{s['tipo']}</span>",
                f"<span class='pill r'>{crono.FASES[s['fase']][0]}</span>"]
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
    lib.hero("Cronograma de estudos", "Uma trilha de blocos numerados, montada pelo peso de cada assunto na prova FGV 2022. "
                                      "Sem datas: sempre que sentar para estudar, faça o próximo bloco.")
    with lib.card("crono_novo"):
        lib.card_title("Monte o seu cronograma", "Responda 3 coisas. A trilha é dividida em Base, Aprofundar e Reta final.")
        new = config_ui(crono.default_cfg(), "novo")
        if new:
            lib.crono_save(new)
            st.rerun()
    st.stop()

# ================================================================ plan
plan = crono.gerar(cfg, data.get("qstats", {}))
slots = plan["slots"]
done = cfg.get("done", {})
pend = [s for s in slots if s["id"] not in done]
ult = max((s["n"] for s in slots if s["id"] in done), default=0)
nxt = next((s for s in pend if s["n"] > ult), pend[0] if pend else None)
pulados = [s for s in pend if s["n"] < ult]
n_done = len(slots) - len(pend)
fase_at = next((f for f in plan["fases"] if nxt and f["ini"] <= nxt["n"] <= f["fim"]), plan["fases"][-1])
horas_rest = sum(s["minutos"] for s in pend) / 60

lib.hero("Cronograma de estudos",
         f"{lib.CARGO_SHORT.get(lib.PICK[cfg['cargo']][0]) if cfg['cargo'] != 'Os dois' else 'Investigador + Perito Química'} · "
         f"{len(slots)} blocos em ordem · simulado a cada {cfg['sim_cada']} blocos · sem datas: faça o próximo bloco sempre que estudar")

lib.kpis([
    ("Próximo bloco", f"#{nxt['n']}" if nxt else "fim", (nxt["disciplina"] or nxt["tipo"]) if nxt else "trilha concluída", lib.NAVY),
    ("Fase atual", fase_at["nome"], f"blocos {fase_at['ini']} a {fase_at['fim']}", lib.BLUE),
    ("Blocos feitos", f"{n_done} / {len(slots)}", f"{n_done / len(slots) * 100:.0f}% da trilha", lib.GREEN),
    ("Pulados", f"{len(pulados)}", "ficaram para trás na ordem" if pulados else "nenhum", lib.RED if pulados else lib.GREEN),
    ("Falta", f"{horas_rest:.0f}h", "de estudo e simulados", lib.NAVY),
])
if plan["cortados"]:
    st.warning(f"O tamanho escolhido não cobre todos os assuntos: {plan['cortados']} bloco(s) de assuntos que caem pouco ficaram de fora. "
               "Escolha um plano maior em **Ajustar o cronograma**.", icon=":material/info:")

# ---------------------------------------------------------------- next blocks + phases
c1, c2 = st.columns([1.35, 1], gap="medium")
with c1:
    with lib.card("hoje"):
        lib.card_title("Próximos blocos", "Faça na ordem e marque cada um ao terminar. Use o timer do bloco no Painel para seguir as 5 etapas.")
        if pend:
            for s in [s for s in pend if s["n"] > ult][:3] or pend[:3]:
                slot_row(s, "prox")
                st.divider()
        else:
            st.success("Você terminou a trilha inteira. Mantenha simulados e Caderno de Erros até a prova.", icon=":material/celebration:")
        if pulados:
            with st.expander(f"{len(pulados)} bloco(s) pulado(s)", icon=":material/history:"):
                st.caption("Ficaram para trás na ordem. Faça quando puder ou marque se já fez.")
                for s in pulados[:12]:
                    slot_row(s, "pul")
with c2:
    with lib.card("fases"):
        lib.card_title("As 3 fases", "Em blocos. A linha marca o próximo bloco.")
        cores = {1: lib.BLUE, 2: lib.GREEN, 3: lib.NAVY}
        fig = go.Figure()
        for f in plan["fases"]:
            nf = [s for s in slots if s["fase"] == f["fase"]]
            feitos = sum(s["id"] in done for s in nf)
            fig.add_trace(go.Bar(y=[f["nome"]], x=[f["fim"] - f["ini"] + 1], base=[f["ini"] - 0.5], orientation="h", width=0.55,
                                 marker=dict(color=cores[f["fase"]], cornerradius=6),
                                 hovertemplate=f"{f['nome']}: blocos {f['ini']} a {f['fim']} · {feitos}/{len(nf)} feitos<extra></extra>"))
        if nxt:
            fig.add_vline(x=nxt["n"], line=dict(color=lib.RED, width=2))
        fig.update_xaxes(showgrid=False, title_text="bloco")
        fig.update_yaxes(autorange="reversed")
        lib.plot(lib.style(fig, 210), key="fases")
        for f in plan["fases"]:
            nf = [s for s in slots if s["fase"] == f["fase"]]
            feitos = sum(s["id"] in done for s in nf)
            atual = f["fase"] == fase_at["fase"] and nxt
            st.markdown(f"<div class='prio' style='grid-template-columns:1fr'><div class='t' style='color:{cores[f['fase']]}'>"
                        f"{f['fase']}. {f['nome']} {'· agora' if atual else ''}</div>"
                        f"<div class='d'>blocos {f['ini']} a {f['fim']} · {feitos}/{len(nf)} feitos · {f['desc']}</div></div>",
                        unsafe_allow_html=True)

# ---------------------------------------------------------------- trail
with lib.card("semana"):
    lib.seq_page(slots, done, "crono_pag", lambda s: crono.TIPO_COR[s["tipo"]], lambda s: s["disciplina"] or s["tipo"])

# ---------------------------------------------------------------- distribution
with lib.card("dist"):
    lib.card_title("Onde vai o seu tempo", "Blocos de estudo e revisão por disciplina na trilha inteira. Verde = já feitos.")
    cnt, fe = defaultdict(int), defaultdict(int)
    for s in slots:
        if s["disciplina"]:
            cnt[s["disciplina"]] += 1
            fe[s["disciplina"]] += s["id"] in done
    items = sorted(cnt, key=lambda k: cnt[k])
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[fe[k] for k in items], y=items, orientation="h", width=0.6, name="Feitos",
                         marker=dict(color=lib.GREEN, cornerradius=4), hovertemplate="%{y}: %{x} feitos<extra></extra>"))
    fig.add_trace(go.Bar(x=[cnt[k] - fe[k] for k in items], y=items, orientation="h", width=0.6, name="A fazer",
                         marker=dict(color=lib.BLUE, cornerradius=4), text=[f"{fe[k]}/{cnt[k]}" for k in items],
                         textposition="outside", cliponaxis=False, textfont=dict(color=lib.TEXT),
                         hovertemplate="%{y}: %{x} a fazer<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(showgrid=False, showticklabels=False)
    lib.plot(lib.style(fig, 60 + 30 * len(items), legend=True), key="dist")

# ---------------------------------------------------------------- full plan, export, settings
with st.expander("Plano completo", icon=":material/table_view:"):
    rows = [{"#": s["n"], "Fase": crono.FASES[s["fase"]][0], "Tipo": s["tipo"], "Disciplina": s["disciplina"],
             "Bloco": done.get(s["id"]) if isinstance(done.get(s["id"]), str) else s["titulo"], "Min": s["minutos"],
             "Feito": s["id"] in done} for s in slots]
    st.dataframe(rows, hide_index=True, width="stretch", height=380)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter=";")
    w.writeheader()
    w.writerows(rows)
    st.download_button("Baixar planilha (.csv)", "\ufeff" + buf.getvalue(), file_name="cronograma-pcam.csv", mime="text/csv",
                       icon=":material/download:")

with st.expander("Ajustar o cronograma", icon=":material/tune:"):
    st.caption("Ao salvar, a trilha é refeita com as novas opções. Os assuntos da Base que você já marcou não se repetem.")
    new = config_ui(cfg, "edit")
    if new:
        if new["cargo"] != cfg["cargo"]:
            lib.crono_save({**crono.default_cfg(), **{k: new[k] for k in ("cargo", "tamanho", "sim_cada")},
                            "done_antes": cfg.get("done_antes", 0) + len(done)})
        else:
            feitos = set(cfg.get("feitos_base", [])) | {s["key"] for s in slots if s["id"] in done and s["fase"] == 1}
            lib.crono_save({**new, "feitos_base": sorted(feitos), "done": {}, "done_antes": cfg.get("done_antes", 0) + len(done)})
        ss.pop("crono_pag", None)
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
