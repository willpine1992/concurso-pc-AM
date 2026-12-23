"""Shared data, theme, charts and the browser-storage bridge for the PC-AM dashboard."""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote_plus

import pandas  # noqa: F401  (import once up front; parallel page threads can race on it)
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).parent

# ---------------------------------------------------------------- palette
NAVY = "#0e3a5b"
BLUE = "#1a6fa0"      # Investigador (validated pair)
GREEN = "#2f9e6e"     # Perito Química (validated pair)
TEXT = "#1c2b39"
MUTED = "#5f7184"
GRID = "#e4eaf0"
RED = "#b93a32"
SEQ = ["#d7e7f2", "#a9cbe1", "#6fa6cb", "#3b82b4", "#1a6fa0", "#124e72", "#0e3a5b"]  # petrol ramp, light→dark

INV = "Investigador"
QUI = "Perito Criminal (Química)"
CARGO_COLOR = {INV: BLUE, QUI: GREEN}
CARGO_SHORT = {INV: "Investigador", QUI: "Perito Química"}
PICK = {"Investigador": [INV], "Perito Química": [QUI], "Os dois": [INV, QUI]}

# from Edital 02/2021 (consolidated, 30/09/2022)
EDITAL = {
    INV: {"vagas": 200, "salario": "R$ 12.948,78", "minutos": 270},
    QUI: {"vagas": 3, "salario": "R$ 16.237,85", "minutos": 270},
}
NOTA_CORTE = 48  # mínimo de acertos em 80 (item 8.20)


# ---------------------------------------------------------------- data
@st.cache_data
def load():
    data = json.loads((ROOT / "data" / "questoes.json").read_text(encoding="utf-8"))
    return data["meta"], data["questoes"]


def questions(cargos: list[str] | None = None) -> list[dict]:
    _, qs = load()
    return [q for q in qs if not cargos or q["cargo"] in cargos]


def by_id() -> dict[str, dict]:
    return {q["id"]: q for q in questions()}


def youtube(assunto: str, disciplina: str) -> str:
    if disciplina.startswith("Química"):
        q = f"{assunto} química perícia criminal aula"
    else:
        q = f"{assunto} {disciplina} aula concurso polícia civil"
    return "https://www.youtube.com/results?search_query=" + quote_plus(q)


# ---------------------------------------------------------------- theme
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif; }
h1, h2, h3, h4, .kpi .v, .hero-title { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important; letter-spacing: -0.02em; color: #0e3a5b; }
.stApp {
  background:
    radial-gradient(1100px 520px at 0% -10%, #dbe8f3 0%, rgba(219,232,243,0) 60%),
    radial-gradient(900px 480px at 100% -5%, #dff0e7 0%, rgba(223,240,231,0) 55%),
    #eef3f7;
}
.block-container { padding-top: 4.2rem; padding-bottom: 3rem; max-width: 1280px; }
/* glass cards = st.container(border=True) */
div[data-testid="stVerticalBlock"][class*="st-key-card"] {
  background: rgba(255,255,255,0.80);
  border: 1px solid rgba(214,224,234,0.95) !important;
  border-radius: 22px !important;
  box-shadow: 0 10px 30px rgba(14,58,91,0.07), 0 1px 2px rgba(14,58,91,0.04);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
}
div[data-testid="stVerticalBlock"][class*="st-key-card"] { padding: 18px 20px 16px; }
.card-title { font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; color: #0e3a5b; font-size: 1.05rem; margin: 0; }
.card-sub { color: #5f7184; font-size: .86rem; margin: 2px 0 6px; }
/* KPI tiles */
.kpis { display: grid; grid-template-columns: repeat(var(--n, 5), minmax(0, 1fr)); gap: 14px; margin: 4px 0 14px; }
@media (max-width: 900px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.kpi { background: rgba(255,255,255,0.82); border: 1px solid rgba(214,224,234,0.95); border-radius: 20px; padding: 14px 16px 12px;
       box-shadow: 0 10px 30px rgba(14,58,91,0.06); backdrop-filter: blur(12px); position: relative; overflow: hidden; }
.kpi::before { content: ''; position: absolute; left: 0; top: 14px; bottom: 14px; width: 4px; border-radius: 0 4px 4px 0; background: var(--c, #1a6fa0); }
.kpi .k { color: #5f7184; font-size: .82rem; font-weight: 600; }
.kpi .v { font-size: 1.85rem; font-weight: 800; line-height: 1.15; margin-top: 2px; font-variant-numeric: tabular-nums; }
.kpi .s { color: #5f7184; font-size: .78rem; margin-top: 2px; }
.hero { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 6px; }
.hero-title { font-size: 1.9rem; font-weight: 800; margin: 0; line-height: 1.15; }
.hero-sub { color: #5f7184; margin: 4px 0 0; }
.pill { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: .78rem; font-weight: 700; background: #e3eef6; color: #1a6fa0; margin-right: 6px; }
.pill.g { background: #e2f3ea; color: #1f7a52; }
.pill.r { background: #f8e6e4; color: #b93a32; }
.prio { display: grid; grid-template-columns: 1fr auto; gap: 2px 10px; padding: 9px 0; border-top: 1px solid #e8eef3; align-items: center; }
.prio:first-child { border-top: 0; }
.prio .t { font-weight: 650; color: #1c2b39; font-size: .95rem; }
.prio .d { color: #5f7184; font-size: .8rem; }
.prio .bar { grid-column: 1 / -1; height: 6px; border-radius: 6px; background: #edf2f6; overflow: hidden; }
.prio .bar > div { height: 100%; background: #1a6fa0; border-radius: 0 6px 6px 0; }
.prio a { font-size: .8rem; font-weight: 700; color: #1a6fa0; text-decoration: none; white-space: nowrap; }
/* hide the zero-height storage bridge */
div[data-testid="stElementContainer"]:has(iframe[height="0"]) { display: none; }
/* top nav polish */
header[data-testid="stHeader"] { background: rgba(238,243,247,0.75); backdrop-filter: blur(10px); }
div[data-testid="stSegmentedControl"] button, div[data-testid="stPills"] button { min-height: 40px; }
/* cronograma: week grid */
.wk { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; margin-top: 6px; }
@media (max-width: 1000px) { .wk { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.wkd { background: rgba(246,249,251,0.9); border: 1px solid #e1e9f0; border-radius: 16px; padding: 10px 9px; min-height: 130px; }
.wkd.today { border: 2px solid #1a6fa0; background: #fff; }
.wkd.off { opacity: .6; }
.wkd h5 { margin: 0 0 7px; font-size: .8rem; color: #5f7184; font-weight: 700; font-family: 'Inter', sans-serif !important; }
.blk { border-left: 4px solid var(--c); background: #fff; border-radius: 8px; padding: 6px 8px; margin-bottom: 6px;
       font-size: .76rem; line-height: 1.28; color: #1c2b39; box-shadow: 0 1px 2px rgba(14,58,91,0.05); }
.blk .d { color: var(--c); font-size: .68rem; font-weight: 700; margin-bottom: 1px; }
.blk.ok { opacity: .5; text-decoration: line-through; }
/* cronograma: block trail */
.seq { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 8px; margin-top: 6px; }
.seq .blk { margin: 0; min-height: 64px; }
.seq .blk .n { float: right; color: #8a9aab; font-weight: 700; font-size: .68rem; }
.seq .blk.next { outline: 2px solid #1a6fa0; outline-offset: 1px; }
.seq .blk.skip { background: #fdf3f2; }
</style>
"""


def setup_page():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title: str, sub: str = ""):
    st.markdown(f"<div class='hero'><div><p class='hero-title'>{title}</p>"
                f"<p class='hero-sub'>{sub}</p></div></div>", unsafe_allow_html=True)


def kpis(items: list[tuple]):
    """items: (label, value, sub, color)"""
    html = "".join(
        f"<div class='kpi' style='--c:{c or BLUE}'><div class='k'>{k}</div>"
        f"<div class='v' style='{'font-size:1.3rem;padding-top:.35rem' if len(str(v)) > 9 else ''}'>{v}</div>"
        f"<div class='s'>{s or '&nbsp;'}</div></div>" for k, v, s, c in items)
    st.markdown(f"<div class='kpis' style='--n:{len(items)}'>{html}</div>", unsafe_allow_html=True)


def card(key: str):
    return st.container(key=f"card_{key}")


def card_title(title: str, sub: str = ""):
    st.markdown(f"<p class='card-title'>{title}</p>" + (f"<p class='card-sub'>{sub}</p>" if sub else ""),
                unsafe_allow_html=True)


def cargo_picker(key: str = "cargo_sel", allow_both: bool = True, label: str = "Cargo") -> list[str]:
    opts = list(PICK) if allow_both else ["Investigador", "Perito Química"]
    if st.session_state.get(key) not in opts:
        g = st.session_state.get("cargo_global")
        st.session_state[key] = g if g in opts else ("Os dois" if "Os dois" in opts else opts[0])
    val = st.segmented_control(label, opts, key=key, label_visibility="collapsed")
    if val is None:
        val = opts[0]
    if allow_both:
        st.session_state["cargo_global"] = val
    return PICK[val]


# ---------------------------------------------------------------- plotly
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


def style(fig: go.Figure, height: int = 320, legend: bool = False) -> go.Figure:
    fig.update_layout(
        template="none", height=height, margin=dict(l=6, r=10, t=10, b=6),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", color=TEXT, size=13),
        hoverlabel=dict(bgcolor="white", bordercolor="#d6e0ea", font=dict(color=TEXT, size=13)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=MUTED)),
        bargap=0.35,
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, tickfont=dict(color=MUTED))
    return fig


def plot(fig: go.Figure, key: str | None = None):
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG, key=key)


# ---------------------------------------------------------------- browser storage bridge
_component = components.declare_component("pcam", path=str(ROOT / "pcam_component"))
EMPTY = {"rev": -1, "historico": [], "erros": {}, "qstats": {}, "sessao": None, "crono": None, "mbase": None}


def component(mode: str, key: str, **kwargs):
    return _component(mode=mode, key=key, default=None, **kwargs)


def store() -> dict:
    """Progress lives in the iPad browser (localStorage). This pulls a snapshot into the session."""
    ss = st.session_state
    known = ss.get("store", EMPTY).get("rev", -1)
    restore = ss.get("restore")  # (id, payload)
    v = component("bridge", key="bridge", known_rev=known,
                  restore=restore[1] if restore else None, restore_id=restore[0] if restore else None,
                  clear_session=ss.pop("clear_session", False),
                  crono_write=ss["crono_write"][1] if ss.get("crono_write") else None,
                  kv_writes=[{"k": k, "v": w[1]} for k, w in ss.get("kv_write", {}).items()])
    if isinstance(v, dict) and v.get("rev") != known:
        ss["store"] = v
    return ss.get("store", EMPTY)


_sid_n = [0]


def new_sid() -> str:
    _sid_n[0] += 1
    return f"s{int(time.time() * 1000)}_{_sid_n[0]}"


def crono_get(data: dict) -> dict | None:
    """Study plan settings + checked blocks. A pending write wins until the browser confirms it."""
    ss = st.session_state
    w = ss.get("crono_write")
    if w:
        if (data.get("crono") or {}).get("wid") == w[0]:
            ss.pop("crono_write")
            return data["crono"]
        return w[1]
    return data.get("crono")


def crono_save(cfg: dict):
    cfg = dict(cfg)
    cfg["wid"] = new_sid()
    st.session_state["crono_write"] = (cfg["wid"], cfg)


# ---------------------------------------------------------------- analytics
def topic_table(cargos: list[str], qstats: dict) -> list[dict]:
    """One row per (disciplina, assunto) with frequency and the user's own hit rate."""
    rows: dict[tuple, dict] = {}
    for q in questions(cargos):
        k = (q["disciplina"], q["assunto"])
        r = rows.setdefault(k, {"disciplina": k[0], "assunto": k[1], "questoes": 0, "cargos": set(),
                                "t": 0, "a": 0, "ids": []})
        r["questoes"] += 1
        r["cargos"].add(CARGO_SHORT[q["cargo"]])
        r["ids"].append(q["id"])
        s = qstats.get(q["id"])
        if s:
            r["t"] += s.get("t", 0)
            r["a"] += s.get("a", 0)
    out = []
    for r in rows.values():
        r["acerto"] = (r["a"] / r["t"]) if r["t"] else None
        # Bayesian estimate so unseen topics rank by weight; seen ones by weight x error rate
        est = (r["a"] + 1) / (r["t"] + 2)
        r["prioridade"] = r["questoes"] * (1 - est)
        r["cargos"] = " · ".join(sorted(r["cargos"]))
        out.append(r)
    return sorted(out, key=lambda r: (-r["questoes"], r["assunto"]))


def disc_counts(cargos: list[str]) -> dict[str, Counter]:
    out: dict[str, Counter] = defaultdict(Counter)
    for q in questions(cargos):
        out[q["cargo"]][q["disciplina"]] += 1
    return out


def kv_get(data: dict, k: str) -> dict | None:
    """Generic browser-stored document (e.g. 'mbase'). A pending write wins until the browser confirms it."""
    pend = st.session_state.setdefault("kv_write", {})
    w = pend.get(k)
    if w:
        if (data.get(k) or {}).get("wid") == w[0]:
            pend.pop(k)
            return data[k]
        return w[1]
    return data.get(k)


def kv_save(k: str, v: dict):
    v = dict(v)
    v["wid"] = new_sid()
    st.session_state.setdefault("kv_write", {})[k] = (v["wid"], v)


def seq_page(slots: list, done: dict, ss_key: str, cor, rotulo, por_pagina: int = 24):
    """Numbered block trail, one page at a time. Opens on the page holding the next block."""
    ult = max((s["n"] for s in slots if s["id"] in done), default=0)
    pend = [s["n"] for s in slots if s["id"] not in done]
    nxt = next((n for n in pend if n > ult), pend[0] if pend else len(slots))
    n_pag = max(1, -(-len(slots) // por_pagina))
    pag = st.session_state.get(ss_key, (nxt - 1) // por_pagina)
    pag = min(max(pag, 0), n_pag - 1)
    ini = pag * por_pagina
    t1, t2 = st.columns([3, 2], vertical_alignment="center")
    with t1:
        card_title(f"Blocos {ini + 1} a {min(ini + por_pagina, len(slots))} de {len(slots)}",
                   "Siga na ordem. Contorno azul = próximo · riscado = feito · fundo rosado = pulado.")
    with t2:
        b1, b2, b3 = st.columns(3)
        if b1.button("◀", width="stretch", key=f"{ss_key}_prev", disabled=pag == 0):
            st.session_state[ss_key] = pag - 1
            st.rerun()
        if b2.button("Próximo", width="stretch", key=f"{ss_key}_now"):
            st.session_state.pop(ss_key, None)
            st.rerun()
        if b3.button("▶", width="stretch", key=f"{ss_key}_next", disabled=pag >= n_pag - 1):
            st.session_state[ss_key] = pag + 1
            st.rerun()
    cells = []
    for s in slots[ini:ini + por_pagina]:
        cls = "blk" + (" ok" if s["id"] in done else (" next" if s["n"] == nxt else (" skip" if s["n"] < ult else "")))
        cells.append(f"<div class='{cls}' style='--c:{cor(s)}'><span class='n'>#{s['n']}</span>"
                     f"<div class='d'>{rotulo(s)}</div>{s['titulo']}</div>")
    st.markdown(f"<div class='seq'>{''.join(cells)}</div>", unsafe_allow_html=True)
