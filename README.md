# Estudo PC-AM: Investigador e Perito Criminal (Química)

Dashboard em Python (Streamlit) com as questões reais da prova FGV 2022.

| Página | O que tem |
|---|---|
| **Painel** | KPIs, um timer do bloco de 60 min (5/10/25/15/5, com bipe), o que estudar agora, a evolução do acerto, o acerto por disciplina, a constância e um backup |
| **Matérias base** | As 7 disciplinas de todo concurso policial (Português, Constitucional, Administrativo, Penal, Processo Penal, Direitos Humanos e Legislação Penal Especial): 65 tópicos com resumo, pegadinhas, base legal e termos de busca para o YouTube, mais um cronograma próprio em blocos numerados, com 2 passadas (teoria e revisão) |
| **Cronograma** | Trilha de blocos numerados de 60 min, sem datas, em 3 fases (Base, Aprofundar, Reta final), pelo peso de cada assunto na prova. Tem simulado e Caderno de Erros a cada N blocos, marcar como feito, blocos pulados e planilha (.csv). Sempre que sentar para estudar, faça o próximo bloco |
| **Núcleo comum** | As disciplinas comuns a PC-AM, PRF e PF (matriz por cargo), seu acerto nelas, treino só do núcleo, comparativo e estratégia pré-edital (`nucleo.py`, igual no painel da PRF) |
| **O que cai** | O peso por disciplina, um mapa dos assuntos, o que vale para as duas provas e uma tabela com filtro, links do YouTube e "Treinar selecionados" |
| **Simulado** | Prova completa (4h30), por assunto, aleatório ou meus erros. Tem cronômetro, cartão-resposta, marcar para revisar, riscar alternativa, correção na hora ou no final e o botão **Estudar este assunto** em cada questão. No resultado dá para filtrar Errei / Em branco / Acertei / Todas |
| **Caderno de Erros** | Uma anotação por erro, a questão com o gabarito e um link para a página da prova original |

## Rodar no computador
```
pip install -r requirements.txt
streamlit run app.py
```

## Publicar grátis para usar no iPad (Streamlit Community Cloud)
1. Crie um repositório no GitHub (pode ser privado) e envie esta pasta inteira (`pcam-dashboard`).
2. Entre em https://share.streamlit.io com a conta do GitHub. Toque em **Create app**, escolha o repositório, a branch `main` e o arquivo `app.py`, e depois **Deploy**.
3. No iPad, abra o link no Safari. Toque em Compartilhar e depois em **Adicionar à Tela de Início**.

## Onde fica o progresso
O progresso (respostas, Caderno de Erros, blocos, os dois cronogramas e simulado em andamento) fica salvo **no navegador do aparelho** (localStorage), não no servidor.
Para levar o progresso para outro aparelho, use **Painel → Backup**: baixe o arquivo em um aparelho e restaure no outro.
Um app parado no Streamlit Cloud "dorme" depois de alguns dias. É só tocar em "wake up", e nada se perde.

## Dados
Os resumos de estudo ficam em `data/conteudo/*.md`, com um `# Disciplina` e um `## Assunto` por tópico. Dá para editar ou acrescentar direto no GitHub.

O arquivo `data/questoes.json` traz 80 questões de Investigador e 80 de Perito Criminal Química, com o gabarito definitivo e as anuladas marcadas.
Os PDFs originais ficam em `static/`. A corte usada é a do edital: 48 de 80.
