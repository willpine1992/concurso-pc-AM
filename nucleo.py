"""Núcleo comum PC-AM · PRF · PF: the subjects shared by the three police exams, one study base for all of them.

Same file in the PC-AM and PRF dashboards. Each page adds its own progress section on top of this shared data.
Sources: PC-AM Edital 02/2021 (FGV) and its 2022 exams, PRF Edital 1/2021 (Cebraspe), PF Edital 1/2025 (Cebraspe),
summarised by the user's notes. PF rows were not checked item by item against the 2025 edital.
"""
import streamlit as st

import lib

CARGOS = [
    # key, label, sub, color
    ("inv", "PC-AM Investigador", "FGV · 2021/22", "#1a6fa0"),
    ("per", "PC-AM Perito", "FGV · 2021/22", "#2f9e6e"),
    ("prf", "PRF Policial", "Cebraspe · 2021", "#c98a00"),
    ("pfa", "PF Agente", "Cebraspe · 2025", "#0e3a5b"),
    ("pfp", "PF Perito", "Cebraspe · 2025", "#6b4fa0"),
]

# Cell values: "x" = charged, "+" = heavy weight in that exam, "?" = in the notes but no item in the 2022 exam, "" = not charged.
NUCLEO = [
    ("Língua Portuguesa", {"inv": "x", "per": "x", "prf": "x", "pfa": "x", "pfp": "x"},
     "Interpretação pesa muito na FGV e no Cebraspe. Na PRF inclui Redação Oficial."),
    ("Raciocínio Lógico-Matemático", {"inv": "x", "per": "?", "prf": "x", "pfa": "x", "pfp": "x"},
     "Na prova de Perito Química da PC-AM (2022) não caiu nenhuma questão de RLM."),
    ("Informática", {"inv": "x", "per": "x", "prf": "x", "pfa": "+", "pfp": "x"},
     "Na PF Agente é muito mais profunda: cerca de 30% da prova."),
    ("Direito Administrativo", {"inv": "x", "per": "?", "prf": "x", "pfa": "x", "pfp": "x"},
     "Na prova de Perito Química da PC-AM (2022) não caiu nenhuma questão de Administrativo."),
    ("Direito Constitucional", {"inv": "x", "per": "x", "prf": "x", "pfa": "x", "pfp": "x"}, ""),
    ("Direito Penal", {"inv": "x", "per": "x", "prf": "x", "pfa": "x", "pfp": "x"},
     "Parte geral do CP e crimes contra a pessoa, o patrimônio e a administração pública."),
    ("Direito Processual Penal", {"inv": "x", "per": "x", "prf": "x", "pfa": "x", "pfp": "x"},
     "Inquérito policial, provas e prisões; para perito, cadeia de custódia."),
]
NUCLEO_DISC = [d for d, _, _ in NUCLEO]

EXTRAS = [
    ("Legislação especial / extravagante", {"inv": "x", "per": "x", "prf": "x", "pfa": "x", "pfp": "x"}),
    ("Direitos Humanos", {"inv": "", "per": "", "prf": "x", "pfa": "x", "pfp": "x"}),
    ("História e Geografia do Amazonas", {"inv": "x", "per": "x", "prf": "", "pfa": "", "pfp": ""}),
    ("Administração e Contabilidade", {"inv": "x", "per": "", "prf": "", "pfa": "+", "pfp": ""}),
    ("Estatística", {"inv": "", "per": "", "prf": "", "pfa": "+", "pfp": ""}),
    ("Legislação de Trânsito", {"inv": "", "per": "", "prf": "+", "pfa": "", "pfp": ""}),
    ("Física, Ética, Geopolítica e Língua Estrangeira", {"inv": "", "per": "", "prf": "x", "pfa": "", "pfp": ""}),
    ("Específicas da formação + Criminalística / Medicina Legal", {"inv": "", "per": "+", "prf": "", "pfa": "", "pfp": "+"}),
]

COMPARATIVO = [
    ("PC-AM · Investigador", "Português, RLM, Informática, Administrativo, Constitucional, Penal, Processo Penal e Legislação Extravagante.",
     "História e Geografia do Amazonas, Noções de Administração e Noções de Contabilidade."),
    ("PC-AM · Perito Criminal", "Português, Informática, História/Geografia do AM e noções de Direito (Constitucional, Penal, Processo Penal).",
     "Área da formação (ex.: Química, Farmácia, Biologia, Engenharia, TI) e Criminalística / Medicina Legal."),
    ("PRF · Policial Rodoviário", "Português (com Redação Oficial), RLM, Informática, Administrativo, Constitucional, Penal, Processo Penal, Direitos Humanos e Legislação Especial.",
     "Legislação de Trânsito (CTB e resoluções, 25% da prova), Física, Ética, Geopolítica e Inglês ou Espanhol."),
    ("PF · Agente", "Português, RLM, Informática (peso altíssimo), Administrativo, Constitucional, Penal, Processo Penal, Direitos Humanos e Legislação Especial.",
     "Contabilidade Geral e Estatística: com Informática, mais da metade da prova objetiva."),
    ("PF · Perito Criminal", "Português, Informática, RLM, Administrativo, Constitucional, Penal, Processo Penal, Direitos Humanos e Legislação Especial.",
     "Área do cargo (ex.: Química, Contábeis, TI, Genética) e Criminalística."),
]

ESTRATEGIA = [
    ("Comece pelo núcleo comum",
     "Domine Português, RLM e os quatro Direitos (Constitucional, Administrativo, Penal e Processo Penal) antes de abrir as matérias de um único edital. Informática entra junto: cai em todos."),
    ("Escolha a linha principal: operacional ou pericial",
     "Operacional (PF Agente, PC-AM Investigador, PRF): traga Contabilidade e Informática avançada cedo, pois são longas e servem a mais de um concurso. "
     "Pericial (PF e PC-AM Perito): troque Contabilidade e Trânsito pelo estudo contínuo da sua graduação e de Criminalística / Cadeia de Custódia."),
    ("Feche cada edital com as específicas dele",
     "Quando um edital sair, o núcleo já está pronto e o tempo vai para o que só ele cobra: Trânsito e Física na PRF, Contabilidade e Estatística na PF, Amazonas na PC-AM."),
]

CSS = """
<style>
.nmx { width: 100%; border-collapse: separate; border-spacing: 0 4px; font-size: .88rem; }
.nmx th { font-weight: 700; color: #5f7184; font-size: .76rem; text-align: center; padding: 2px 6px; line-height: 1.2; }
.nmx th small { display: block; font-weight: 500; color: #8a9aab; }
.nmx th:first-child, .nmx td:first-child { text-align: left; }
.nmx td { background: rgba(255,255,255,.85); padding: 7px 8px; text-align: center; border-top: 1px solid #e4eaf0; border-bottom: 1px solid #e4eaf0; }
.nmx td:first-child { border-left: 1px solid #e4eaf0; border-radius: 10px 0 0 10px; font-weight: 650; color: #1c2b39; }
.nmx td:last-child { border-right: 1px solid #e4eaf0; border-radius: 0 10px 10px 0; color: #5f7184; font-size: .8rem; }
.nmx tr.core td:first-child { box-shadow: inset 4px 0 0 #1a6fa0; }
.nmx .dot { display: inline-block; width: 14px; height: 14px; border-radius: 50%; background: var(--c); vertical-align: middle; }
.nmx .dot.big { width: 18px; height: 18px; box-shadow: 0 0 0 3px color-mix(in srgb, var(--c) 25%, transparent); }
.nmx .dot.q { background: transparent; border: 2px dashed var(--c); width: 12px; height: 12px; }
.nmx .sep td { background: transparent; border: 0; color: #5f7184; font-weight: 700; font-size: .78rem; padding: 10px 0 0; box-shadow: none; }
.nleg { color: #5f7184; font-size: .8rem; margin-top: 6px; }
.nleg .dot { display: inline-block; width: 11px; height: 11px; border-radius: 50%; background: #5f7184; margin: 0 4px 0 10px; vertical-align: -1px; }
.nleg .dot.q { background: transparent; border: 2px dashed #5f7184; width: 9px; height: 9px; }
.nstep { display: flex; gap: 12px; margin: 0 0 12px; }
.nstep .i { flex: 0 0 30px; height: 30px; border-radius: 50%; background: #0e3a5b; color: #fff; font-weight: 800; display: grid; place-items: center; }
.nstep b { color: #0e3a5b; }
.nstep p { margin: 2px 0 0; color: #1c2b39; font-size: .92rem; line-height: 1.5; }
</style>
"""


def _cell(v: str, cor: str) -> str:
    if v == "+":
        return f"<span class='dot big' style='--c:{cor}' title='peso alto'></span>"
    if v == "x":
        return f"<span class='dot' style='--c:{cor}' title='cai'></span>"
    if v == "?":
        return f"<span class='dot q' style='--c:{cor}' title='não caiu na prova de 2022'></span>"
    return "<span style='color:#c5d0db'>·</span>"


def matriz():
    st.markdown(CSS, unsafe_allow_html=True)
    head = "".join(f"<th>{lbl}<small>{sub}</small></th>" for _, lbl, sub, _ in CARGOS)
    rows = []
    for d, cel, nota in NUCLEO:
        tds = "".join(f"<td>{_cell(cel[k], c)}</td>" for k, _, _, c in CARGOS)
        rows.append(f"<tr class='core'><td>{d}</td>{tds}<td>{nota}</td></tr>")
    rows.append(f"<tr class='sep'><td colspan='{len(CARGOS) + 2}'>Além do núcleo</td></tr>")
    for d, cel in EXTRAS:
        tds = "".join(f"<td>{_cell(cel[k], c)}</td>" for k, _, _, c in CARGOS)
        n = sum(1 for v in cel.values() if v and v != "?")
        rows.append(f"<tr><td>{d}</td>{tds}<td>{n} de {len(CARGOS)} cargos</td></tr>")
    st.markdown(f"<div style='overflow-x:auto'><table class='nmx'><thead><tr><th>Disciplina</th>{head}<th>Observação</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></div>"
                "<div class='nleg'>Legenda:<span class='dot'></span>cai<span class='dot' style='width:15px;height:15px'></span>peso alto"
                "<span class='dot q'></span>está nas anotações, mas não caiu na prova de 2022</div>", unsafe_allow_html=True)


def comparativo():
    import pandas as pd
    st.dataframe(pd.DataFrame(COMPARATIVO, columns=["Concurso / cargo", "Base comum e diferenciais", "Específicas de peso"]),
                 hide_index=True, width="stretch",
                 column_config={"Concurso / cargo": st.column_config.TextColumn(width="small"),
                                "Base comum e diferenciais": st.column_config.TextColumn(width="large"),
                                "Específicas de peso": st.column_config.TextColumn(width="large")})


def estrategia():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown("".join(f"<div class='nstep'><div class='i'>{i}</div><div><b>{t}</b><p>{p}</p></div></div>"
                        for i, (t, p) in enumerate(ESTRATEGIA, 1)), unsafe_allow_html=True)


def pagina_topo(sub: str):
    lib.hero("Núcleo comum", sub)
    lib.kpis([
        ("Disciplinas do núcleo", f"{len(NUCLEO)}", "cobradas em todos os cargos", lib.NAVY),
        ("Concursos", "3", "PC-AM · PRF · PF", lib.BLUE),
        ("Cargos comparados", f"{len(CARGOS)}", "operacionais e periciais", lib.GREEN),
        ("Banca", "FGV · Cebraspe", "PC-AM foi FGV; PRF e PF, Cebraspe", lib.MUTED),
    ])
    with lib.card("nuc_mx"):
        lib.card_title("O que cada cargo cobra", "Linhas com faixa azul formam o núcleo comum: estudadas uma vez, servem aos três concursos.")
        matriz()


def pagina_fim():
    c1, c2 = st.columns([1.25, 1], gap="medium")
    with c1:
        with lib.card("nuc_cmp"):
            lib.card_title("Comparativo por concurso e cargo", "PC-AM 2021, PRF 2021 e PF 2025.")
            comparativo()
    with c2:
        with lib.card("nuc_est"):
            lib.card_title("Estratégia pré-edital", "Ordem recomendada.")
            estrategia()
    st.caption("Fontes: Edital PC-AM 02/2021 (FGV), Edital PRF 1/2021 (Cebraspe) e Edital PF 1/2025 (Cebraspe), resumidos nas suas anotações. "
               "As células de PC-AM foram conferidas com as provas de 2022 deste banco; as de PF vêm das anotações e valem conferência no edital.")
