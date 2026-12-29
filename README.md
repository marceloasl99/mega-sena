# 🎯 Mega-Sena Analytics & Bolão Optimizer

> **Análise estatística rigorosa, planejamento financeiro e otimização combinatória para a Mega-Sena** —
> com dados reais do histórico oficial (concursos 1–3099), testes estatísticos, simulação Monte Carlo,
> regras oficiais do Bolão CAIXA e um app web que funciona direto no navegador.

[![GitHub Pages](https://img.shields.io/badge/app%20online-GitHub%20Pages-2ea44f?logo=github)](https://marceloasl99.github.io/mega-sena/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python)](mega-sena-analytics/requirements.txt)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-ff4b4b?logo=streamlit)](mega-sena-analytics/dashboard.py)
[![Tests](https://img.shields.io/badge/tests-22%20passing-brightgreen)](mega-sena-analytics/tests/)

> ⚠️ **Não afiliado à CAIXA.** Ferramenta educacional e de pesquisa.
> Frequências históricas **não alteram** a probabilidade de sorteios futuros justos.
> Aposte com responsabilidade.

---

## 🌐 Aplicativo web — use agora, sem instalar nada

**▶ [Abrir o app online](https://marceloasl99.github.io/mega-sena/)**
(ou abra `mega-sena-bolao-optimizer.html` localmente — é um único arquivo, ~113 KB, zero dependências)

O app reúne em 5 abas tudo o que você precisa para planejar apostas e bolões:

| Aba | O que faz |
|---|---|
| **🎲 Simular** | Digite um valor (ex.: R$ 200), escolha a estratégia e receba os jogos prontos para copiar — com a chance real de cada prêmio |
| **📊 Estatística** | Frequências reais dos 3.099 concursos embutidas no arquivo: ranking de dezenas, gráfico do volante, mais/menos sorteadas |
| **📖 Guia** | Como apostar online sem sair de casa (app Loterias CAIXA, portal, Pix/cartão), Mega da Virada 2026, regras de bolão e CPF |
| **👥 Bolões** | Orçamento + participantes → valor por pessoa, cotas, rateio de prêmios e validação automática das regras oficiais |
| **🔢 Modalidades** | Comparador 6–20 dezenas: custo oficial, combinações internas e probabilidades exatas |

**Recursos:** countdown ao vivo para o sorteio da Mega da Virada, persistência em `localStorage`,
exportação em **PDF, TXT, CSV e JSON**, combinatória verificada contra a tabela oficial da CAIXA.

---

## 🐍 Projeto Python — análise completa

### Instalação

```bash
cd mega-sena-analytics
pip install -r requirements.txt   # streamlit, plotly, pandas, numpy, scipy, reportlab, requests
```

### Como usar

```bash
# Dashboard interativo (9 páginas) → http://localhost:8501
streamlit run dashboard.py

# Pipeline completo → gera results/ (CSVs + relatório PDF)
python gerar_entregaveis.py --orcamento 200 --participantes 4 --seed 42

# Atualizar histórico direto da API oficial da CAIXA (requer internet)
python -m modules.coleta_dados --atualizar

# Testes
pytest tests/ -v    # 22 testes
```

### As 9 páginas do dashboard

1. **Visão Geral** — métricas da base, Mega da Virada e recomendação automática de composição
2. **Análise Estatística** — heatmap no formato do volante, z-scores, ranking com correções
   múltiplas, atrasos, pares/trincas e padrões estruturais (soma, faixas, consecutivos)
3. **Planejador Financeiro** — orçamento, reservas, tarifa de serviço, cenários rápidos
4. **Comparador de Modalidades** — 6 a 20 dezenas com probabilidades exatas
5. **Gerador de Apostas** — 6 estratégias de geração + exportação CSV/texto
6. **Comparador de Estratégias** — igualdade de condições, métricas de cobertura
7. **Simulador Monte Carlo** — ≥100 mil sorteios uniformes contra carteiras reais
8. **Gestão do Bolão** — participantes, cotas, rateio de prêmios por cenário, recibos CAIXA
9. **Histórico e Auditoria** — atualização online, divergências documentadas, PDF

---

## 🧮 Arquitetura e metodologia

```
mega-sena-analytics/
├── dashboard.py               # Interface Streamlit (9 páginas)
├── gerar_entregaveis.py       # Pipeline CLI reproduzível
├── pesquisa_previa_mega_sena_2026.md   # Fonte auditada das frequências
├── modules/
│   ├── probabilidades.py      # Hipergeométrica exata, preço C(n,6)×R$6, valor esperado
│   ├── combinatoria.py        # Dezenas/pares/trincas cobertas, matriz de sobreposição
│   ├── analise_estatistica.py # χ² sem reposição, Bonferroni, Benjamini-Hochberg, Monte Carlo
│   ├── gerador_apostas.py     # aleatoria | historico_completo | historico_recente | mista
│   │                          # diversificacao | otimizacao_combinatoria
│   ├── otimizador.py          # Cenários A–F por orçamento + recomendação c/ parecer técnico
│   ├── simulador.py           # Monte Carlo vetorizado (chunked GEMM), IC95% Wilson
│   ├── bolao.py               # Regras CAIXA, recibos, rateio, relatório PDF
│   └── coleta_dados.py        # API CAIXA, validação, auditoria SHA-256, modo offline
├── tests/                     # 22 testes pytest
├── data/                      # historico_original/tratado.csv, frequencias, atrasos, metadata
└── results/                   # Entregáveis gerados (gitignored — regenera com o pipeline)
```

### Decisões técnicas relevantes

- **Probabilidades exatas**, nunca simuladas: P(Sena) = 1/50.063.860 por aposta simples;
  uma aposta de *n* dezenas contém C(n,6) combinações e custa C(n,6) × R$ 6,00 —
  logo **mesma probabilidade por real gasto**, sempre
- **Qui-quadrado corrigido para amostragem sem reposição** (fator 59/54) e dupla
  correção de comparações múltiplas (Bonferroni + Benjamini-Hochberg)
- **Monte Carlo vetorizado** para uniformidade histórica e simulação de carteiras,
  com variáveis controladas (common random numbers) para comparações justas
- **Seed reproduzível** em todos os geradores — resultados auditáveis
- **Auditoria de dados**: SHA-256 dos arquivos, validação de 6 dezenas ∈ [1,60],
  concursos sequenciais, divergências vs. fonte secundária documentadas (8 × ±1)

---

## 📊 Resultados da análise (histórico 1–3099)

### Teste de uniformidade

| Métrica | Valor |
|---|---|
| Qui-quadrado corrigido Q (gl=59) | **93,62** |
| p-valor | **0,0028** → rejeita uniformidade perfeita |
| Amplitude observada | 115 aparições (250–365) |

> Interpretação honesta: o histórico **não** é perfeitamente uniforme — mas isso mede o
> passado (trocas de equipamento ao longo de 30 anos). **Não constitui vantagem preditiva**:
> em sorteios justos, cada dezena tem 10% de chance em todo concurso.

### Frequências extremas

| Categoria | Dezenas |
|---|---|
| 🔥 Mais frequentes | 10 (365), 53 (352), 05 (337), 37 (336), 27 (334) |
| ❄️ Menos frequentes | 26 (250), 21 (262), 55 (265), 15 (276), 22 (281) |
| ⏳ Mais atrasadas pós-3099 | 26 (52 concursos), 56 (41), 15 (39) |

### Comparação de estratégias (igualdade de condições, 33 jogos)

| Estratégia | Dezenas cobertas | Pares únicos | P(Sena) |
|---|---:|---:|---|
| Aleatória | 58/60 | 437 | idêntica |
| Histórico completo | 57/60 | 442 | idêntica |
| Mista | 59/60 | 437 | idêntica |
| Diversificação | 60/60 | 454 | idêntica |
| **Otimização combinatória** | **60/60** | **495** | idêntica |

**Conclusão central do projeto:** não existe estratégia com maior probabilidade de Sena —
o que muda é a *cobertura descritiva* e a *sobreposição* entre apostas.

---

## 🎰 Mega da Virada 2026 — Concurso 3100

| Item | Informação |
|---|---|
| Prêmio estimado | **~R$ 1 bilhão** (acumulado parcial ~R$ 199M) |
| Sorteio | **01/01/2027 às 11h** |
| Apostas individuais | até 31/12/2026 às 22h |
| Cotas de bolões digitais | até 01/01/2027 às 9h |
| Onde comprar | app **Loterias CAIXA** ou `loteriasonline.caixa.gov.br` (CPF + Pix/cartão) |

### Regras do Bolão CAIXA (verificadas em 29/12/2026)

| Dezenas/aposta | Cotas | Valor do bolão | Cota mínima |
|---|---|---|---|
| 6 | 2–8 | R$ 18–60 | R$ 7,00 |
| 7 | 2–50 | R$ 42–420 | R$ 8,00 |
| 8–9 | 2–100 | C(n,6) × R$6 | R$ 8,00 |
| 10+ | 2–100 | C(n,6) × R$6 | = bolão mín./100 |

Regras comuns: **máx. 10 apostas por recibo**, todas com a **mesma quantidade de dezenas**;
cada cota gera **recibo individual** resgatável pelo próprio CPF; tarifa de serviço de até
**35%** em bolões prontos/canal online (bolão montado pelo grupo no balcão pode ter tarifa zero).

---

## 🧪 Experimento documentado — backtest dos jogos com viés

Dois lotes de 100 jogos gerados com ponderação por frequência histórica foram testados
contra os concursos 3080–3099 (**4.000 apostas, R$ 24.000 simulados**):

| Lote | Base de frequências | Sena | Quina | Quadra |
|---|---|---|---|---|
| 1 | concursos 1–3099 | 0 | 0 | 0 |
| 2 | concursos 1–3079 (out-of-sample) | 0 | 0 | 0 |

Esperado: ~1,7 Quadras no total · Obtido: 0 (probabilidade ~18% — resultado comum).

> **Conclusão honesta:** com 4.000 apostas não há poder estatístico para distinguir viés de
> aleatoriedade. O projeto registra o experimento justamente para documentar esse limite —
> é o comportamento correto de uma ferramenta que se propõe rigorosa.

Os arquivos dos jogos estão na raiz: `apostas_100_jogos_vies_*.csv/.txt`.

---

## 📄 Entregáveis do pipeline (`results/`)

| Arquivo | Conteúdo |
|---|---|
| `comparacao_modalidades.csv` | Tabela completa 6–20 dezenas |
| `comparacao_estrategias.csv` | 6 estratégias em igualdade de condições |
| `apostas_geradas.csv` | Carteira da estratégia recomendada |
| `simulacao_monte_carlo_carteiras.csv` | Resultados dos ≥100 mil sorteios |
| `recibos_bolao_caixa.csv` | Plano de recibos compatível com regras CAIXA |
| `participacao_bolao.csv` | Rateio de prêmios por participante |
| `relatorio_estatistico.pdf` | Relatório completo (ReportLab) |

---

## 🛠️ Stack

`Python 3.10+` · `Streamlit` · `Plotly` · `Pandas`/`NumPy` · `SciPy` · `ReportLab` · `Requests` · `pytest`

## 📜 Fontes de dados

- **CAIXA — Loterias** (API oficial `servicebus2.caixa.gov.br/portaldeloterias`)
- **Arquivo Mega** (histórico consolidado 1–3099)
- **LotoGestão — Dados Abertos**
- **IA da Loteria** (frequências pós-3099)
- Pesquisa prévia auditada em `pesquisa_previa_mega_sena_2026.md` (SHA-256 registrado)

## ⚖️ Limitações conhecidas

- Análise **descritiva, não preditiva** — atrasos e frequências não aumentam chances futuras
- Base histórica vai até o concurso 3099; Mega da Virada (3100) ainda não ocorreu
- Regras do Bolão CAIXA podem mudar — o código valida e sinaliza via coluna `alertas`
