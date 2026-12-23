"""Builds the study schedule: 60-minute blocks distributed by the weight of each topic in the exam."""
from collections import defaultdict

import lib

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
DIAS_LONGO = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
TIPO_COR = {"Estudo": lib.BLUE, "Revisão": lib.GREEN, "Simulado": lib.NAVY, "Véspera": lib.MUTED}
FASES = {
    1: ("Base", "Ver todo o edital, do assunto que mais cai para o que menos cai. Cada bloco: um assunto."),
    2: ("Aprofundar", "Voltar aos assuntos que mais caem e aos que você mais erra, com muitas questões."),
    3: ("Reta final", "Só revisão por disciplina, Caderno de Erros e provas completas."),
}
DETALHE = {
    "Estudo": "Bloco de 60 min: 5 lembrar sem olhar · 10 questões · 25 teoria só no que errou · 15 questões · 5 fechar.",
    "Revisão": "Refaça as questões do assunto e os seus erros, releia o resumo e termine com questões novas.",
}


TAMANHOS = {120: "Enxuto · 120 blocos", 200: "Médio · 200 blocos", 300: "Completo · 300 blocos"}
SIM_CADA = [6, 10, 14]


def default_cfg() -> dict:
    return {"cargo": "Investigador", "tamanho": 200, "sim_cada": 10, "done": {}, "feitos_base": [], "done_antes": 0}


def migrar(cfg: dict | None) -> dict | None:
    """Plans from the old date-based version become block-based; date-keyed marks are dropped."""
    if not cfg or "cargo" not in cfg:
        return None
    if "tamanho" in cfg:
        return cfg
    return {**default_cfg(), "cargo": cfg["cargo"], "feitos_base": cfg.get("feitos_base", []),
            "done_antes": cfg.get("done_antes", 0) + len(cfg.get("done", {}))}


def _fair(queues: dict, weight: dict) -> list:
    """Weighted interleaving: each discipline appears in proportion to its weight, never twice in a row if avoidable."""
    served = defaultdict(int)
    out, last = [], None
    while any(queues.values()):
        cand = [d for d, q in queues.items() if q]
        alt = [d for d in cand if d != last] or cand
        d = min(alt, key=lambda d: ((served[d] + 1) / weight[d], -weight[d]))
        out.append(queues[d].pop(0))
        served[d] += 1
        last = d
    return out


def _unit(disc, rows, fase, parte=None, tipo="Estudo"):
    assuntos = [r["assunto"] for r in rows]
    titulo = " + ".join(assuntos) + (f" (parte {parte[0]}/{parte[1]})" if parte else "")
    return {"tipo": tipo, "fase": fase, "disciplina": disc, "assuntos": assuntos, "titulo": titulo,
            "questoes": sum(r["questoes"] for r in rows), "key": f"{disc}|{titulo}"}


def _base_queues(by_disc: dict, alvo: int, skip: set) -> dict:
    """Phase-1 units per discipline. Blocks per topic grow with its number of questions, up to ~alvo blocks in total."""
    def build(k, paired):
        qs = {}
        for d, rs in by_disc.items():
            rs = sorted(rs, key=lambda r: (-r["questoes"], r["assunto"]))
            us = []
            if paired:
                for r in (r for r in rs if r["questoes"] >= 2):
                    us.append(_unit(d, [r], 1))
                small = [r for r in rs if r["questoes"] == 1]
                us += [_unit(d, small[i:i + 2], 1) for i in range(0, len(small), 2)]
            else:
                for r in rs:
                    n = max(1, round(r["questoes"] * k))
                    us += [_unit(d, [r], 1, (j + 1, n) if n > 1 else None) for j in range(n)]
            qs[d] = [u for u in us if u["key"] not in skip]
        return qs

    n_topics = sum(len(rs) for rs in by_disc.values())
    if n_topics > alvo:
        return build(0, True)
    best, k = build(0, False), 0.0
    while k < 6:
        k += 0.05
        q = build(k, False)
        if sum(len(v) for v in q.values()) > alvo:
            break
        best = q
    return best


def gerar(cfg: dict, qstats: dict) -> dict:
    """The plan is an ordered list of numbered blocks, with no dates: study the next one whenever you sit down."""
    cargos = lib.PICK[cfg["cargo"]]
    m, sim_cada = int(cfg.get("tamanho", 200)), int(cfg.get("sim_cada", 10))
    rows = lib.topic_table(cargos, qstats)
    by_disc = defaultdict(list)
    for r in rows:
        by_disc[r["disciplina"]].append(r)
    peso = {d: sum(r["questoes"] for r in rs) for d, rs in by_disc.items()}

    n_final = max(10, round(m * 0.15))
    n_pre = m - n_final

    # ---- phase 1: about 55% of the blocks before the final stretch
    base = _fair(_base_queues(by_disc, max(1, round(n_pre * 0.55)), set(cfg.get("feitos_base", []))), peso)
    cortados = max(0, len(base) - n_pre)
    base = base[:n_pre]

    # ---- phase 2: repeat topics by weight x estimated error rate
    picks = defaultdict(int)
    fase2, last = [], None
    for _ in range(n_pre - len(base)):
        cand = [r for r in rows if r["disciplina"] != last] or rows
        r = max(cand, key=lambda r: r["prioridade"] / (1 + picks[(r["disciplina"], r["assunto"])]))
        picks[(r["disciplina"], r["assunto"])] += 1
        u = _unit(r["disciplina"], [r], 2, tipo="Revisão")
        u["titulo"] = f"2ª rodada: {r['assunto']}"
        u["key"] = f"{r['disciplina']}|2|{r['assunto']}"
        fase2.append(u)
        last = r["disciplina"]

    # ---- phase 3: weighted rotation of whole-discipline reviews
    fase3, served, last = [], defaultdict(int), None
    for _ in range(n_final):
        alt = [d for d in by_disc if d != last] or list(by_disc)
        d = min(alt, key=lambda d: ((served[d] + 1) / peso[d], -peso[d]))
        served[d] += 1
        last = d
        fase3.append({"tipo": "Revisão", "fase": 3, "disciplina": d, "assuntos": [r["assunto"] for r in by_disc[d]],
                      "titulo": f"Revisão geral: {d}", "questoes": peso[d], "key": f"rev3|{d}",
                      "detalhe": "Releia seus resumos da disciplina, refaça os erros dela no Caderno e faça 15 a 20 questões."})

    # ---- a simulado + error notebook after every `sim_cada` study blocks
    cargo_alt = cargos if len(cargos) == 1 else [lib.INV, lib.QUI]
    seq, sim_n = [], 0
    for i, u in enumerate(base + fase2 + fase3, 1):
        seq.append(dict(u))
        if i % sim_cada == 0:
            fase = u["fase"]
            if fase == 1:
                sim = {"titulo": "Mini-simulado: 20 questões aleatórias", "modo": "Aleatório", "qtd": "20", "minutos": 60,
                       "detalhe": "Correção no final e cronômetro ligado. Depois anote cada erro no Caderno."}
            elif fase == 2 and sim_n % 2:
                sim = {"titulo": "Simulado: 40 questões aleatórias", "modo": "Aleatório", "qtd": "40", "minutos": 135,
                       "detalhe": "Ritmo de prova: cerca de 3 minutos por questão."}
            else:
                cg = cargo_alt[sim_n % len(cargo_alt)]
                sim = {"titulo": f"Prova completa: {lib.CARGO_SHORT[cg]} (80 questões, 4h30)", "modo": "Prova completa",
                       "cargo_sim": lib.CARGO_SHORT[cg], "minutos": 270,
                       "detalhe": "Simule a prova real: mesmo horário, sem pausas. Meta: 48 acertos ou mais."}
            sim_n += 1
            seq.append({"tipo": "Simulado", "fase": fase, "disciplina": "", "assuntos": [], "key": "sim", "questoes": 0, **sim})
            seq.append({"tipo": "Revisão", "fase": fase, "disciplina": "", "assuntos": [], "key": "caderno", "questoes": 0,
                        "titulo": "Caderno de Erros", "modo": "Meus erros",
                        "detalhe": "Escreva erro + correção de cada questão errada e refaça as erradas (simulado no modo Meus erros)."})
    seq.append({"tipo": "Véspera", "fase": 3, "disciplina": "", "assuntos": [], "key": "vespera", "questoes": 0,
                "titulo": "Véspera da prova: revisão leve",
                "detalhe": "No máximo 1 hora relendo o Caderno de Erros. Separe documento e caneta preta, confira o local e durma cedo."})

    for n, u in enumerate(seq, 1):
        u["n"] = n
        u["id"] = f"b{n}"
        u.setdefault("minutos", 60)
        u.setdefault("detalhe", DETALHE.get(u["tipo"], ""))

    fases = []
    for f in (1, 2, 3):
        ns = [u["n"] for u in seq if u["fase"] == f]
        if ns:
            fases.append({"fase": f, "nome": FASES[f][0], "ini": min(ns), "fim": max(ns), "desc": FASES[f][1]})
    return {"slots": seq, "fases": fases, "cortados": cortados, "cargos": cargos, "n_assuntos": len(rows)}
