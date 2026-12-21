"""Study content per topic: data/conteudo/*.md, one '# Disciplina' + '## Assunto' section each."""
import html
import re
from pathlib import Path
from urllib.parse import quote_plus

import streamlit as st

DIR = Path(__file__).parent / "data" / "conteudo"
FILES = ["direito_constitucional", "direito_administrativo", "direito_penal", "processo_penal", "direitos_humanos",
         "legislacao_especial", "legislacao_medicina", "portugues_rlm_info", "geo_adm_contab", "quimica", "base_extras"]

# The professor's base subjects, in study order. Topic order inside each subject is pedagogical (basics first).
BASE = {
    "Língua Portuguesa": ("Português", [
        "Interpretação e tipologia textual", "Gramática e ortografia", "Sintaxe e pontuação", "Conectivos e coesão",
        "Semântica e vocabulário", "Reescrita de frases", "Figuras de linguagem", "Argumentação e tipos de raciocínio"]),
    "Direito Constitucional": ("Direito Constitucional", [
        "Princípios fundamentais (arts. 1º a 4º)", "Direitos e garantias fundamentais", "Remédios constitucionais",
        "Direitos sociais", "Direitos políticos e nacionalidade", "Organização do Estado e competências",
        "Administração pública na CF", "Segurança pública (art. 144)", "Ordem social (meio ambiente, seguridade)"]),
    "Direito Administrativo": ("Direito Administrativo", [
        "Princípios e organização da Administração", "Poderes administrativos", "Atos administrativos",
        "Agentes públicos e regime disciplinar", "Responsabilidade civil do Estado", "Improbidade administrativa",
        "Controle da administração", "Licitações e contratos", "Estatuto da Pessoa com Deficiência"]),
    "Direito Penal": ("Direito Penal", [
        "Princípios do direito penal", "Lei penal no tempo", "Teoria do crime", "Iter criminis, tentativa e consumação",
        "Excludentes de ilicitude e erro", "Concurso de pessoas e concurso de crimes", "Aplicação da pena (dosimetria)",
        "Prescrição e extinção da punibilidade", "Crimes contra a pessoa", "Crimes contra a honra",
        "Crimes contra o patrimônio", "Crimes contra a dignidade sexual", "Crimes contra a saúde pública",
        "Crimes contra a administração pública"]),
    "Direito Processual Penal": ("Direito Processual Penal", [
        "Princípios e sistema acusatório (juiz das garantias)", "Inquérito policial", "Ação penal", "Competência",
        "Provas (busca, interceptação, prova ilícita)", "Exame de corpo de delito e perícias", "Cadeia de custódia",
        "Prisões e medidas cautelares", "Medidas assecuratórias", "Execução penal (LEP)"]),
    "Direitos Humanos": ("Direitos Humanos", [
        "Teoria geral dos direitos humanos", "Declaração Universal dos Direitos Humanos (1948)",
        "Tratados de direitos humanos na Constituição", "Pacto de San José da Costa Rica e sistema interamericano",
        "Uso da força e atuação policial", "Tortura, presos e grupos vulneráveis"]),
    "Legislação Penal Extravagante": ("Legislação Penal Especial", [
        "Crimes hediondos (Lei 8.072/90)", "Lei de Drogas (Lei 11.343/2006)", "Estatuto do Desarmamento (Lei 10.826/2003)",
        "Lei Maria da Penha (Lei 11.340/2006)", "Abuso de autoridade (Lei 13.869/2019)", "Lei de Tortura (Lei 9.455/97)",
        "Organização criminosa (Lei 12.850/2013)", "ECA: ato infracional e medidas socioeducativas", "Crimes de trânsito (CTB)"]),
}
BASE_COR = {"Língua Portuguesa": "#1a6fa0", "Direito Constitucional": "#0e3a5b", "Direito Administrativo": "#3b82b4",
            "Direito Penal": "#b93a32", "Direito Processual Penal": "#8a5a00", "Direitos Humanos": "#2f9e6e",
            "Legislação Penal Extravagante": "#6b4fa0"}


def _inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<i>\1</i>", s)
    return s


def to_html(md: str) -> str:
    out, para, stack, table = [], [], [], []

    def flush_para():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()

    def close_lists(level=-1):
        while stack and stack[-1][0] > level:
            out.append(f"</li></{stack.pop()[1]}>")

    def flush_table():
        if not table:
            return
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table
                if not re.fullmatch(r"\|?[\s:|-]+\|?", r.strip())]
        h = "".join(f"<th>{_inline(c)}</th>" for c in rows[0])
        b = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
        out.append(f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>")
        table.clear()

    for line in md.splitlines():
        if line.strip().startswith("|"):
            flush_para()
            table.append(line)
            continue
        flush_table()
        m = re.match(r"^( *)(-|\d+\.) (.*)$", line)
        if m:
            flush_para()
            lvl, kind = len(m.group(1)) // 2, ("ol" if m.group(2)[0].isdigit() else "ul")
            if stack and stack[-1][0] == lvl and stack[-1][1] != kind:
                out.append(f"</li></{stack.pop()[1]}>")
            if not stack or stack[-1][0] < lvl:
                out.append(f"<{kind}><li>")
                stack.append((lvl, kind))
            else:
                close_lists(lvl)
                if stack and stack[-1][0] == lvl:
                    out.append("</li><li>")
                else:
                    out.append(f"<{kind}><li>")
                    stack.append((lvl, kind))
            out.append(_inline(m.group(3)))
            continue
        if line.startswith("### "):
            flush_para()
            close_lists()
            out.append(f"<h4>{_inline(line[4:])}</h4>")
        elif not line.strip():
            flush_para()
            if not stack:
                continue
        else:
            if stack and line.startswith("  "):
                out.append(" " + _inline(line.strip()))
            else:
                close_lists()
                para.append(line.strip())
    flush_para()
    flush_table()
    close_lists()
    return "".join(out)


def termos(assunto: str, disciplina: str) -> list[str]:
    """Search terms to paste into YouTube."""
    base = re.sub(r"\s*\([^)]*\)", "", assunto).strip()
    if disciplina == "Química (específica)":
        return [f"{base} aula", f"{base} perícia criminal química", f"{base} questões concurso perito"]
    if disciplina in ("Geografia e História do Amazonas",):
        return [f"{base} Amazonas aula", f"{base} Amazonas concurso PC-AM", f"{base} Amazonas resumo"]
    label = {"Língua Portuguesa": "português", "Legislação Penal Extravagante": "legislação penal especial",
             "Raciocínio Lógico-Matemático": "raciocínio lógico"}.get(disciplina, disciplina.lower())
    leg = re.search(r"\(((?:Lei|CTB|LEP)[^)]*)\)", assunto)
    if leg or disciplina == "Legislação Penal Extravagante":
        lei = leg.group(1) if leg else base
        out = [f"{base} aula completa concurso policial", f"{lei} lei seca esquematizada",
               f"{base} questões comentadas polícia civil"]
    else:
        out = [f"{base} {label} aula para concurso", f"{base} questões FGV comentadas", f"{base} resumo polícia civil"]
    return out


def yt(term: str) -> str:
    return "https://www.youtube.com/results?search_query=" + quote_plus(term)


@st.cache_data
def load() -> dict[str, dict]:
    """key 'Disciplina · Assunto' -> {disciplina, assunto, md, html, termos}."""
    out = {}
    for f in FILES:
        p = DIR / f"{f}.md"
        if not p.exists():
            continue
        disc, topic, buf = None, None, []

        def push():
            if disc and topic:
                md = "\n".join(buf).strip()
                out[f"{disc} · {topic}"] = {"disciplina": disc, "assunto": topic, "md": md, "html": to_html(md),
                                            "termos": termos(topic, disc)}

        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                push()
                disc, topic, buf = line[2:].strip(), None, []
            elif line.startswith("## "):
                push()
                topic, buf = line[3:].strip(), []
            else:
                buf.append(line)
        push()
    return out


def get(disciplina: str, assunto: str) -> dict | None:
    return load().get(f"{disciplina} · {assunto}")


def pacote(qs: list[dict]) -> dict:
    """What the JS component needs for a list of questions: html + search terms per topic."""
    c = load()
    out = {}
    for q in qs:
        k = f"{q['disciplina']} · {q['assunto']}"
        if k in c and k not in out:
            out[k] = {"html": c[k]["html"], "termos": c[k]["termos"]}
    return out


CSS = """
<style>
.estudo { font-size: .95rem; line-height: 1.55; color: #1c2b39; }
.estudo h4 { font-family: 'Plus Jakarta Sans', sans-serif; color: #0e3a5b; font-size: 1rem; margin: 14px 0 6px; }
.estudo ul, .estudo ol { margin: 4px 0 8px 0; padding-left: 1.3rem; }
.estudo li { margin: 3px 0; }
.estudo table { border-collapse: collapse; margin: 6px 0; font-size: .9rem; }
.estudo th, .estudo td { border: 1px solid #dfe6ee; padding: 4px 10px; text-align: left; }
.estudo th { background: #f3f6f9; }
.estudo a { color: #1a6fa0; font-weight: 600; }
</style>
"""


def render(disciplina: str, assunto: str, key: str, show_title: bool = False):
    """Study panel inside a Streamlit page: content + YouTube terms with copy buttons."""
    c = get(disciplina, assunto)
    if show_title:
        st.markdown(f"**{assunto}** · {disciplina}")
    if not c:
        st.caption("Ainda sem resumo para este assunto.")
        t = termos(assunto, disciplina)
    else:
        st.html(CSS + f"<div class='estudo'>{c['html']}</div>")
        t = c["termos"]
    st.markdown("**Vídeo-aulas no YouTube** — copie um termo ou toque para buscar:")
    for i, term in enumerate(t):
        a, b = st.columns([5, 1.2], vertical_alignment="center")
        a.code(term, language=None, wrap_lines=True)
        b.link_button("▶ Buscar", yt(term), width="stretch", key=f"yt_{key}_{i}")
