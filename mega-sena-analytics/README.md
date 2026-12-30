# Mega-Sena Analytics & Bolão Optimizer

Ferramenta completa de **análise estatística, planejamento financeiro e otimização combinatória**
para apostas na Mega-Sena — com dados reais do histórico oficial (3.099+ concursos), testes
estatísticos rigorosos, Monte Carlo e geração de recibos compatíveis com as regras do Bolão CAIXA.

> ⚠️ **Ferramenta não afiliada à CAIXA.** Análise com fins informativos e educacionais.
> Frequências históricas **não alteram a probabilidade** de sorteios futuros justos.
> Aposte com responsabilidade.

---

## 📁 Estrutura do projeto

```
mega-sena-analytics/
├── dashboard.py                  # Dashboard Streamlit interativo (13 páginas)
├── docs/PESQUISA_LITERATURA.md   # Pesquisa agregada: 18 fontes + o que foi testado/descartado
├── gerar_entregaveis.py          # Pipeline CLI que gera todos os resultados
├── pesquisa_previa_mega_sena_2026.md   # Pesquisa-base (obrigatória p/ localizar_raiz_projeto)
├── requirements.txt              # Dependências Python
├── README.md                     # Este arquivo
├── modules/
│   ├── probabilidades.py         # Probabilidades exatas, preço, valor esperado
│   ├── combinatoria.py           # Cobertura de dezenas/pares/trincas, sobreposição
│   ├── analise_estatistica.py    # Qui-quadrado, Bonferroni/BH, Monte Carlo
│   ├── gerador_apostas.py        # 6 estratégias de geração de carteiras
│   ├── otimizador.py             # Cenários A–F por orçamento + recomendação
│   ├── simulador.py              # Monte Carlo de concursos x carteiras
│   ├── bolao.py                  # Regras CAIXA, recibos, rateio, PDF
│   ├── coleta_dados.py           # Download e validação do histórico CAIXA
│   ├── base_enriquecida.py       # (novo) ganhadores/prêmios das 3 faixas, arrecadação, ordem de sorteio
│   ├── premiacao.py              # (novo) regras oficiais, retorno empírico, valor esperado com rateio
│   ├── popularidade.py           # (novo) seleção consciente — o único efeito real em loteria
│   ├── roda.py                   # (novo) rodas com garantia verificada (covering/lotto designs)
│   ├── aleatoriedade.py          # (novo) 13 testes com p-valores calibrados por Monte Carlo
│   └── dashboard_extra.py        # (novo) páginas 10-13 do dashboard
├── tests/                        # pytest — 52 testes
├── docs/PESQUISA_LITERATURA.md   # (novo) pesquisa agregada: 18 fontes, métodos e descartes
├── data/                         # base completa + bruta, modelo_popularidade.json, metadata
└── results/                      # Entregáveis: CSVs, JSONs e PDF

../mega-sena-bolao-optimizer.html # Aplicativo web standalone (ver seção abaixo)
```

---

## 🚀 Instalação e uso

```bash
cd mega-sena-analytics
pip install -r requirements.txt

# Dashboard interativo (http://localhost:8501)
streamlit run dashboard.py

# Pipeline completo: gera resultados/*.csv, *.json e relatorio_estatistico.pdf
python gerar_entregaveis.py --orcamento 200 --participantes 4 --seed 42

# Atualizar histórico da Mega-Sena direto da API oficial da CAIXA (requer internet)
python -m modules.coleta_dados --atualizar

# Testes
pytest tests/ -v
```

### Dashboard (13 páginas)

1. **Visão Geral** — métricas da base, Mega da Virada e recomendação automática
2. **Análise Estatística** — heatmap do volante, z-scores, ranking, atrasos, pares/trincas, padrões estruturais
3. **Planejador Financeiro** — orçamento, cotas, cenários rápidos, modalidades de organização
4. **Comparador de Modalidades** — 6 a 20 dezenas: custo, combinações, P(Sena)
5. **Gerador de Apostas** — 6 estratégias, plano de modalidades, exportação CSV/TXT
6. **Comparador de Estratégias** — igualdade de condições (mesmo orçamento/plano)
7. **Simulador Monte Carlo** — 100 mil+ sorteios uniformes contra carteiras reais
8. **Gestão do Bolão** — participantes, cotas, rateio de prêmios, plano de recibos CAIXA
9. **Histórico e Auditoria** — atualização online, divergências documentadas, PDF
10. **Prêmios e Valor Esperado** — *(novo)* regras oficiais, retorno empírico, EV por faixa, Mega da Virada
11. **Popularidade e Rateio** — *(novo)* modelo de seleção consciente e gerador de combinações impopulares
12. **Rodas com Garantia** — *(novo)* geração, verificação exaustiva e Monte Carlo comparativo
13. **Testes de Aleatoriedade** — *(novo)* posição, espera, soma, estratégias walk-forward, sobredispersão

---

## 🧮 Fundamentos matemáticos (honestidade analítica)

- **Aposta simples (6 dezenas):** C(60,6) = **50.063.860** combinações → P(Sena) = 1/50.063.860
- **Aposta de *n* dezenas:** contém C(n,6) combinações → custa C(n,6) × R$ 6,00
  → **exatamente a mesma probabilidade de uma aposta simples por R$ 6**. A diferença é só
  operacional (concentração de prêmios menores, menos recibos).
- **Todas as estratégias** (aleatória, histórica, recente, mista, diversificada, otimizada)
  têm **P(Sena) idêntica** em igualdade de combinações compradas. O que muda é a cobertura
  descritiva de dezenas/pares/trincas e a sobreposição entre apostas.
- Teste de uniformidade (qui-quadrado corrigido sem reposição, Q = 59/54·χ²):
  Q ≈ **93,62** (gl=59), p ≈ **0,0028** → rejeita uniformidade perfeita no histórico
  (pode refletir trocas de equipamento em 30 anos; **não é evidência preditiva**).

### Achados do histórico (concursos 1–3099)

| Métrica | Valor |
|---|---|
| Mais frequentes | 10 (365), 53 (352), 05 (337), 37 (336), 27 (334) |
| Menos frequentes | 26 (250), 21 (262), 55 (265), 15 (276), 22 (281) |
| Mais atrasadas (pós-3099) | 26 (52 concursos), 56 (41), 15 (39) |
| Líder últimos 100 | dezena 30 (17) |
| Top pares/trincas | Bonferroni sobre 1.770 pares e 34.220 trincas |

---

## 🎰 Mega da Virada 2026 — Concurso 3100

- **Prêmio estimado:** ~R$ 1 bilhão (já acumulado ~R$ 199M)
- **Sorteio:** 01/01/2027 às **11h**
- **Apostas individuais:** até 31/12 às 22h
- **Cotas de bolões digitais:** até 01/01 às 9h
- **Onde apostar:** app **Loterias CAIXA** ou portal `loteriasonline.caixa.gov.br`
  (cadastro com CPF, pagamento Pix/cartão)

### Bolão CAIXA — regras oficiais (verificadas em 29/12/2026)

| Dezenas | Cotas | Valor bolão | Cota mín. |
|---|---|---|---|
| 6 | 2–8 | R$ 18–60 | R$ 7 |
| 7 | 2–50 | R$ 42–420 | R$ 8 |
| 8–9 | 2–100 | conforme C(n,6)×R$6 | R$ 8 |
| 10+ | 2–100 | conforme C(n,6)×R$6 | = bolão mín./100 |

Regras comuns: máx. **10 apostas por recibo**, todas da **mesma quantidade de dezenas**;
tarifa de serviço de até **35%** em bolões prontos/canal online; bolão montado pelo próprio
grupo no balcão pode ter tarifa zero (confirmar no caixa). Cada cota gera **recibo individual**.

---

## 🌐 `mega-sena-bolao-optimizer.html` — aplicativo web standalone

Arquivo único (~113 KB) na raiz de `C:\1\mega\`, sem dependências — basta abrir no navegador.

**5 abas:**
1. **Simular** — digite um valor, escolha estratégia (aleatória, quentes do histórico real,
   diversificada, mista), gere os jogos prontos para copiar e veja a chance real de Sena
2. **Estatística** — dados de frequência embutidos (`FREQ_DATA`), gráfico do volante e ranking
3. **Guia** — como apostar online (app/portal CAIXA), Mega da Virada 3100, regras de bolão
4. **Bolões** — planejador orçamento + participantes → cotas, rateio e recibos
5. **Modalidades** — comparador 6–20 dezenas com matemática exata

**Características:** persistência em `localStorage`, exportação PDF/TXT/CSV/JSON,
combinatória verificada contra a tabela oficial, countdown ao vivo para o sorteio 3100.

---

## 📊 Entregáveis gerados (`results/`)

| Arquivo | Conteúdo |
|---|---|
| `comparacao_modalidades.csv` | Tabela 6–20 dezenas: custo, combinações, probabilidades |
| `apostas_recomendadas.csv` | Carteira da estratégia recomendada |
| `comparacao_estrategias.csv` | 6 estratégias em igualdade de condições |
| `simulacao_monte_carlo.csv` | Resultados dos sorteios simulados |
| `participantes_bolao.csv` | Rateio de prêmios por participante |
| `recibos_bolao_caixa.csv` | Plano de recibos compatível com regras CAIXA |
| `resumo_pipeline.json` | Métricas consolidadas da execução |
| `relatorio_estatistico.pdf` | Relatório completo (ReportLab) |

---

## 🧪 Testes

```bash
pytest tests/ -v   # 22 testes: probabilidades, combinatória, orçamento, bolão, otimizador
```

Cobrem: tabela oficial C(60,6), preço por modalidade, unicidade de combinações,
soma exata da divisão igualitária, tarifa ≤35%, recibos CAIXA, rateio de prêmios,
reprodutibilidade por seed e declaração de empate de P(Sena) entre cenários.

---

## ⚖️ Rigor e limitações

- **P(Sena) é idêntica** para qualquer combinação de 6 dezenas — não existe "número quente"
  que aumente a chance. O projeto **declarar isso explicitamente** em todas as saídas.
- O teste qui-quadrado rejeita uniformidade no histórico agregado, mas isso mede o passado;
  não constitui vantagem preditiva (sorteios são independentes).
- Atraso, frequência e padrões estruturais são apresentados como **descritivos**, com os
  limites estatísticos (Bonferroni/BH) explicitados.
- Regras do Bolão CAIXA são conferidas na fonte oficial e podem mudar — o código
  sinaliza via coluna `alertas` quando um plano não atende às regras.
