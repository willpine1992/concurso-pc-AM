"""Builds the study schedule: 60-minute blocks distributed by the weight of each topic in the exam."""
from collections import defaultdict
from datetime import date, timedelta

import lib

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
DIAS_LONGO = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
TIPO_COR = {"Estudo": lib.BLUE, "Revisão": lib.GREEN, "Simulado": lib.NAVY, "Véspera": lib.MUTED}
FASES = {
    1: ("Base", "Ver todo o edital, do assunto que mais cai para o que menos cai. Cada bloco: um assunto."),
    2: ("Aprofundar", "Voltar aos assuntos que mais caem e aos que você mais erra, com muitas questões."),
    3: ("Reta final", "Só revisão por disciplina, Caderno de Erros e prova completa toda semana."),
}
DETALHE = {
    "Estudo": "Bloco de 60 min: 5 lembrar sem olhar · 10 questões · 25 teoria só no que errou · 15 questões · 5 fechar.",
    "Revisão": "Refaça as questões do assunto e os seus erros, releia o resumo e termine com questões novas.",
}


def default_cfg(today: date) -> dict:
    return {"cargo": "Investigador", "inicio": today.isoformat(), "prova": (today + timedelta(weeks=20)).isoformat(),
            "blocos": 2, "dias": [0, 1, 2, 3, 4, 5], "dia_sim": 5, "done": {}, "feitos_base": [], "done_antes": 0}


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
    cargos = lib.PICK[cfg["cargo"]]
    ini, fim = date.fromisoformat(cfg["inicio"]), date.fromisoformat(cfg["prova"])
    dias, dia_sim, blocos = set(cfg["dias"]), cfg["dia_sim"], int(cfg["blocos"])
    rows = lib.topic_table(cargos, qstats)
    by_disc = defaultdict(list)
    for r in rows:
        by_disc[r["disciplina"]].append(r)
    peso = {d: sum(r["questoes"] for r in rs) for d, rs in by_disc.items()}

    # ---- calendar
    total_dias = max(1, (fim - ini).days)
    final_len = min(max(14, round(total_dias * 0.15)), total_dias // 3)
    final_ini = fim - timedelta(days=final_len)
    cal = [ini + timedelta(days=i) for i in range(total_dias) if (ini + timedelta(days=i)).weekday() in dias]
    estudo_pre = [d for d in cal if d < final_ini and d.weekday() != dia_sim]
    m = len(estudo_pre) * blocos

    # ---- phase 1: about 55% of the study blocks before the final stretch
    base = _fair(_base_queues(by_disc, max(1, round(m * 0.55)), set(cfg.get("feitos_base", []))), peso)
    cortados = max(0, len(base) - m)
    base = base[:m]

    # ---- phase 2: repeat topics by weight x estimated error rate
    picks = defaultdict(int)
    fase2, last = [], None
    for _ in range(m - len(base)):
        cand = [r for r in rows if r["disciplina"] != last] or rows
        r = max(cand, key=lambda r: r["prioridade"] / (1 + picks[(r["disciplina"], r["assunto"])]))
        picks[(r["disciplina"], r["assunto"])] += 1
        u = _unit(r["disciplina"], [r], 2, tipo="Revisão")
        u["titulo"] = f"2ª rodada: {r['assunto']}"
        u["key"] = f"{r['disciplina']}|2|{r['assunto']}"
        fase2.append(u)
        last = r["disciplina"]

    # ---- phase 3: weighted rotation of whole-discipline reviews
    estudo_fin = [d for d in cal if d >= final_ini and d.weekday() != dia_sim]
    order3, served, last = [], defaultdict(int), None
    for _ in range(len(estudo_fin) * blocos):
        alt = [d for d in by_disc if d != last] or list(by_disc)
        d = min(alt, key=lambda d: ((served[d] + 1) / peso[d], -peso[d]))
        served[d] += 1
        last = d
        order3.append({"tipo": "Revisão", "fase": 3, "disciplina": d, "assuntos": [r["assunto"] for r in by_disc[d]],
                       "titulo": f"Revisão geral: {d}", "questoes": peso[d], "key": f"rev3|{d}",
                       "detalhe": "Releia seus resumos da disciplina, refaça os erros dela no Caderno e faça 15 a 20 questões."})

    seq_pre = base + fase2
    slots, i_pre, i_fin, sim_n = [], 0, 0, 0
    cargo_alt = cargos if len(cargos) == 1 else [lib.INV, lib.QUI]
    vespera = fim - timedelta(days=1)
    for d in cal:
        day = []
        if d == vespera:
            day.append({"tipo": "Véspera", "fase": 3, "disciplina": "", "assuntos": [], "key": "vespera", "questoes": 0,
                        "titulo": "Véspera da prova: revisão leve",
                        "detalhe": "No máximo 1 hora relendo o Caderno de Erros. Separe documento e caneta preta, confira o local e durma cedo."})
        elif d.weekday() == dia_sim:
            fase = 3 if d >= final_ini else (1 if i_pre < len(base) else 2)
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
                       "detalhe": "De preferência no horário da prova real. Meta: 48 acertos ou mais."}
            sim_n += 1
            day.append({"tipo": "Simulado", "fase": fase, "disciplina": "", "assuntos": [], "key": "sim", "questoes": 0, **sim})
            day.append({"tipo": "Revisão", "fase": fase, "disciplina": "", "assuntos": [], "key": "caderno", "questoes": 0,
                        "titulo": "Caderno de Erros da semana",
                        "detalhe": "Escreva erro + correção de cada questão errada e refaça as erradas (simulado no modo Meus erros).",
                        "modo": "Meus erros"})
        elif d < final_ini:
            for _ in range(blocos):
                if i_pre < len(seq_pre):
                    day.append(dict(seq_pre[i_pre]))
                    i_pre += 1
        else:
            for _ in range(blocos):
                if i_fin < len(order3):
                    day.append(dict(order3[i_fin]))
                    i_fin += 1
        for k, u in enumerate(day):
            u.setdefault("minutos", 60)
            u.setdefault("detalhe", DETALHE.get(u["tipo"], ""))
            u["id"] = f"{d.isoformat()}#{k}"
            u["data"] = d
            slots.append(u)

    fases = []
    for f in (1, 2, 3):
        ds = [s["data"] for s in slots if s["fase"] == f]
        if ds:
            fases.append({"fase": f, "nome": FASES[f][0], "ini": min(ds), "fim": max(ds), "desc": FASES[f][1]})
    return {"slots": slots, "fases": fases, "cortados": cortados, "final_ini": final_ini, "cargos": cargos,
            "n_assuntos": len(rows)}
