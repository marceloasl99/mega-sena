# 🎯 Mega-Sena Analytics & Bolão Optimizer

> **Análise estatística rigorosa, valor esperado real, modelo de rateio (seleção
> consciente), rodas com garantia verificada e planejamento de bolão** — com os
> 3.099 concursos oficiais (1996-2026), testes estatísticos com p-valores
> calibrados por Monte Carlo, regras oficiais da CAIXA e um app web que roda
> direto no navegador.

[![GitHub Pages](https://img.shields.io/badge/app%20online-GitHub%20Pages-2ea44f?logo=github)](https://marceloasl99.github.io/mega-sena/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python)](mega-sena-analytics/requirements.txt)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit%20·%2013%20p%C3%A1ginas-ff4b4b?logo=streamlit)](mega-sena-analytics/dashboard.py)
[![Tests](https://img.shields.io/badge/tests-52%20passing-brightgreen)](mega-sena-analytics/tests/)

> ⚠️ **Não afiliado à CAIXA.** Ferramenta educacional e de pesquisa.
> Frequências históricas **não alteram** a probabilidade de sorteios futuros justos.
> O valor esperado é **negativo** e nenhuma estratégia o torna positivo.
> Aposte com responsabilidade.

---

## 🔑 A conclusão que vale mais que qualquer "método"

Todos os 50.063.860 sêxtuplos têm a mesma chance. Mas o prêmio é **dividido entre os
acertadores** — e as pessoas não escolhem dezenas ao acaso.

> **O único efeito real, mensurável e explorável em loteria é o rateio.**
> Escolher uma combinação impopular aumenta a sua parte do prêmio em ~1,2x–1,5x.
> Nunca o suficiente para tornar a aposta positiva — mas é real, é medido nos
> dados oficiais brasileiros e está implementado aqui.

| Dezenas ≤ 31 na combinação sorteada | Ganhadores de quadra / esperado | Concursos |
|---:|---:|---:|
| 0 | **0,671** | 17 |
| 1 | 0,720 | 153 |
| 2 | 0,842 | 451 |
| 3 | 0,967 | 698 |
| 4 | 1,097 | 493 |
| 5 | 1,372 | 183 |
| 6 | **1,651** | 34 |

*Evidência sem modelo nenhum, medida em 2.029 concursos com arrecadação publicada
(2009-2026). Combinação com todas as dezenas acima de 31 divide o prêmio com ~2,5×
menos gente.* A pesquisa que sustenta isso está em
[`mega-sena-analytics/docs/PESQUISA_LITERATURA.md`](mega-sena-analytics/docs/PESQUISA_LITERATURA.md)
(Chernoff 1981 · Stern & Cover 1989 · Joe 1990 · Haigh 1997 · Simon 1998 ·
Cox et al. 1998 · Baker & McHale 2009 · Polin et al. 2021).

---

## 🌐 Aplicativo web — use agora, sem instalar nada

**▶ [Abrir o app online](https://marceloasl99.github.io/mega-sena/)**
(ou abra `mega-sena-bolao-optimizer.html` localmente — arquivo único, zero dependências,
links diretos por aba: `#rateio`, `#rodas`, `#simular`…)

| Aba | O que faz |
|---|---|
| **🎲 Simular** | Digite um valor (ex.: R$ 200), escolha a estratégia e receba os jogos prontos — com a chance real de cada prêmio |
| **👥 Bolões** | Orçamento + participantes → valor por pessoa, cotas, rateio e validação das regras oficiais |
| **📝 Como Apostar** | Como apostar online (app Loterias CAIXA, Pix/cartão), Mega da Virada 2026, regras de bolão e CPF |
| **📊 Estatística** | Frequências reais dos 3.099 concursos: ranking de dezenas, volante, mais/menos sorteadas |
| **📐 Modalidades** | Comparador 6–20 dezenas: custo oficial, combinações internas, probabilidades exatas |
| **🧠 Rateio & Valor Esperado** | *(novo)* Índice de popularidade do seu jogo, evidência oficial do efeito aniversário e calculadora de valor esperado com as regras vigentes |
| **🛞 Rodas com Garantia** | *(novo)* Gera rodas (covering/lotto designs) com **garantia verificada exaustivamente**, custo, e a probabilidade real de a garantia ser acionada |

**Recursos:** countdown ao vivo para a Mega da Virada 3100, persistência em
`localStorage`, exportação em PDF/TXT/CSV/JSON.

---

## 🐍 Projeto Python — análise completa

```bash
cd mega-sena-analytics
pip install -r requirements.txt    # streamlit, plotly, pandas, numpy, scipy, reportlab, requests

streamlit run dashboard.py                                         # 13 páginas → localhost:8501
python gerar_entregaveis.py --orcamento 200 --participantes 4      # gera results/ (15 arquivos)
python -m modules.popularidade                                     # modelo de rateio
python -m modules.premiacao                                        # valor esperado e Virada
python -m modules.aleatoriedade                                    # bateria de testes
python -m modules.base_enriquecida                                 # reconstrói e audita a base
pytest tests/ -q                                                   # 52 testes
```

### As 13 páginas do dashboard

1. **Visão Geral** — métricas da base, Mega da Virada, recomendação automática
2. **Análise Estatística** — heatmap do volante, z-scores, correções múltiplas, atrasos, pares/trincas, padrões estruturais
3. **Planejador Financeiro** — orçamento, reservas, tarifa de serviço, cenários rápidos
4. **Comparador de Modalidades** — 6 a 20 dezenas com probabilidades exatas
5. **Gerador de Apostas** — 6 estratégias + exportação
6. **Comparador de Estratégias** — igualdade de condições, métricas de cobertura
7. **Simulador Monte Carlo** — ≥100 mil sorteios uniformes contra carteiras reais
8. **Gestão do Bolão** — cotas, rateio por cenário, recibos CAIXA
9. **Histórico e Auditoria** — atualização online, divergências, PDF
10. **Prêmios e Valor Esperado** — *(novo)* regras oficiais, retorno empírico, EV por faixa, calculadora, Mega da Virada, "quanto tempo até acertar"
11. **Popularidade e Rateio** — *(novo)* modelo de seleção consciente, evidência, teste do seu jogo, gerador de combinações impopulares
12. **Rodas com Garantia** — *(novo)* geração, verificação exaustiva, comparação por Monte Carlo
13. **Testes de Aleatoriedade** — *(novo)* uniformidade, posição de sorteio, espera geométrica, soma, estratégias walk-forward, sobredispersão

---

## 🧮 Arquitetura e metodologia

```
mega-sena-analytics/
├── dashboard.py                       # Interface Streamlit (13 páginas)
├── gerar_entregaveis.py               # Pipeline CLI reproduzível
├── docs/PESQUISA_LITERATURA.md        # Pesquisa agregada + fontes + o que foi descartado
├── pesquisa_previa_mega_sena_2026.md  # Fonte auditada das frequências (SHA-256)
├── modules/
│   ├── base_enriquecida.py   # (novo) base completa: ganhadores e prêmios das 3 faixas,
│   │                         #   arrecadação, ordem de sorteio, eras de preço auditadas
│   ├── premiacao.py          # (novo) regras oficiais (43,79% · 40/13/15/22/10), retorno
│   │                         #   empírico, EV com rateio, simulador da Virada, paciência
│   ├── popularidade.py       # (novo) modelo de seleção consciente: estimação, validação
│   │                         #   fora da amostra, índice e gerador de combinações impopulares
│   ├── roda.py               # (novo) covering/lotto designs: lazy greedy, limite de
│   │                         #   Schönheim, verificação exaustiva, Monte Carlo
│   ├── aleatoriedade.py      # (novo) bateria de testes + calibração Monte Carlo
│   ├── probabilidades.py     # Hipergeométrica exata, preço C(n,6)×R$6, valor esperado
│   ├── combinatoria.py       # Dezenas/pares/trincas cobertas, matriz de sobreposição
│   ├── analise_estatistica.py# χ² sem reposição, Bonferroni, BH, Monte Carlo
│   ├── gerador_apostas.py    # 6 estratégias de geração
│   ├── otimizador.py         # Cenários A–F por orçamento + parecer técnico
│   ├── simulador.py          # Monte Carlo vetorizado, IC95% Wilson
│   ├── bolao.py              # Regras CAIXA, recibos, rateio, relatório PDF
│   ├── coleta_dados.py       # API CAIXA, validação, auditoria SHA-256
│   └── dashboard_extra.py    # (novo) páginas 10-13 do dashboard
├── data/
│   ├── raw/arquivomega_megasena_1-3099.csv   # base bruta da fonte (auditável)
│   ├── historico_completo.csv                # (novo) 3.099 × 33 colunas
│   ├── historico_original.csv / historico_tratado.csv
│   ├── modelo_popularidade.json              # (novo) coeficientes e validação
│   └── metadata_base.json                    # hashes, fontes, datas
├── tests/                    # 52 testes (probabilidades, combinatória, orçamento,
│                             #   popularidade, premiação, rodas, aleatoriedade, base)
└── results/                  # 15 entregáveis gerados (gitignored)
```

### Decisões técnicas que mudaram nesta versão

- **Base de dados real e completa**: ganhadores e prêmios das **três faixas**,
  arrecadação, ordem de sorteio e reserva da Virada para todos os 3.099 concursos —
  mantendo a base bruta da fonte ao lado para auditoria. As 6 dezenas foram conferidas
  contra a base anterior: **zero divergências em 3.099 concursos**.
- **Preços oficiais auditados pelos dados**: detecção de ponto de mudança na série
  arrecadação/bilhetes recupera as eras R$ 3,50 (2015), R$ 4,50 (concurso 2207),
  R$ 5,00 (2023) e R$ 6,00 (concurso 2887) — coincidindo com as portarias.
- **Probabilidades exatas**, nunca simuladas — e conferidas contra a tabela oficial da
  CAIXA (1 em 50.063.860 / 154.518 / 2.332). *Correção desta versão:* C(6,4)·C(54,2) =
  21.465 combinações (a versão anterior usava 13.995 por engano).
- **Qui-quadrado corrigido para amostragem sem reposição** (fator 59/54) e dupla
  correção de comparações múltiplas (Bonferroni + Benjamini-Hochberg).
- **p-valores calibrados por Monte Carlo** onde a estatística não segue a distribuição
  nominal: o qui-quadrado do tempo de espera tem média nula de **2.070**, não 11 —
  sem calibrar, qualquer histórico justo seria "rejeitado".
- **Valor esperado com rateio**: `EV = p_faixa · pote · E[1/(1+Poisson(λ))]`, com
  `λ = N·p·multiplicador`. É a única forma correta de calcular o prêmio **compartilhado**.
- **Seed reproduzível** em todos os geradores — resultados auditáveis.

---

## 📊 Resultados principais (base 1–3099, 11/03/1996 a 15/12/2026)

### Retorno ao apostador

| Métrica | Valor |
|---|---|
| Retorno **empírico** (prêmios pagos ÷ arrecadação) | **32,8%** (2.030 concursos) |
| Perda esperada por R$ 1 apostado | **R$ 0,67** |
| Prêmio bruto previsto na regra vigente | 43,79% |
| Prêmio líquido após IR de 13,8% | 37,75% |

> O valor empírico de 32,8% é consistente com o "prêmio líquido de 32,2%" divulgado
> pela própria CAIXA — o teste definitivo de honestidade do projeto.

### Teste de uniformidade (3.099 concursos)

| Métrica | Valor |
|---|---|
| Qui-quadrado corrigido Q (gl=59) | **93,62** |
| p-valor | **0,0028** → rejeita uniformidade perfeita |
| Amplitude observada | 115 aparições (250–365) |

> Interpretação honesta: o histórico **não** é perfeitamente uniforme — mas isso mede o
> passado (trocas de equipamento ao longo de 30 anos). **Não constitui vantagem
> preditiva**: em sorteios justos, cada dezena tem 10% de chance em todo concurso.

### Bateria de aleatoriedade (13 testes)

| Teste | Resultado | Veredito |
|---|---|---|
| Uniformidade global | p = 0,0028 | rejeita (sem valor preditivo) |
| Posição de sorteio (1ª a 6ª bola) | p = 0,09 a 0,81 | não rejeita |
| Tempo de espera geométrico | p empírico 0,29 | não rejeita |
| Distribuição da soma | p empírico 0,41 | não rejeita |
| Estratégia "mais quentes" | 0,629 vs 0,600 acertos | não rejeita (p = 0,092 c/ Bonferroni) |
| Estratégia "mais atrasadas" | 0,579 vs 0,600 | não rejeita |
| **Sobredispersão dos ganhadores** | índice de Pearson **1.219,5** (Poisson = 1,0) | **rejeita aleatoriedade dos apostadores** |

### Modelo de popularidade (seleção consciente)

| Variável | Efeito por unidade | t |
|---|---:|---:|
| dezena ≤ 31 (aniversário) | × **1,113** | 19,9 |
| dezena ≤ 12 (meses) | × **1,123** | 15,3 |
| dezena redonda (10,20,…,60) | × 0,910 | −10,4 |
| pares consecutivos | × 0,962 | −4,2 |
| dezena par | × 0,984 | −3,1 |

R² = 0,42 · validação fora da amostra r = 0,65 · mesma direção na faixa da quina ·
2.029 concursos · erros-padrão robustos HC1.

### Comparação de estratégias (igualdade de condições, 33 jogos)

| Estratégia | Dezenas cobertas | Pares únicos | P(Sena) |
|---|---:|---:|---|
| Aleatória | 58/60 | 437 | idêntica |
| Histórico completo | 57/60 | 442 | idêntica |
| Mista | 59/60 | 437 | idêntica |
| Diversificação | 60/60 | 454 | idêntica |
| **Otimização combinatória** | **60/60** | **495** | idêntica |

**Conclusão central:** não existe estratégia com maior probabilidade de Sena — o que
muda é a *cobertura descritiva*, a *sobreposição* entre apostas e o *rateio esperado*.

### Rodas com garantia verificada (4 acertos se as 6 sorteadas estiverem no grupo)

| Grupo | Jogos | Custo | Cenários verificados | P(atingir o grupo) |
|---:|---:|---:|---:|---:|
| 10 dezenas | 3 | R$ 18 | 210 | 0,000419% |
| 12 dezenas | 6 | R$ 36 | 924 | 0,001846% |
| 14 dezenas | 18 | R$ 108 | 3.003 | 0,005998% |
| 15 dezenas | 24 | R$ 144 | 5.005 | 0,009997% |

> Compare: um único volante de 15 dezenas custa R$ 30.030 e tem a *mesma* garantia
> condicional. A roda entrega a garantia por R$ 144 — mas a garantia só é acionada em
> ~0,01% dos sorteios. É seguro estatístico, não vantagem.

---

## 🎰 Mega da Virada 2026 — Concurso 3100

| Item | Informação |
|---|---|
| Prêmio estimado | **R$ 1 bilhão** (reserva acumulada: R$ 198,9 milhões) |
| Sorteio | **01/01/2027 às 11h** |
| Apostas individuais | até 31/12/2026 às 22h |
| Cotas de bolões digitais | até 01/01/2027 às 9h |
| Onde comprar | app **Loterias CAIXA** ou `loteriasonline.caixa.gov.br` (CPF + Pix/cartão) |

Com ~500 milhões de apostas em circulação, o esperado são ~10 co-acertadores da sena;
a probabilidade de ganhar **sozinho** é ~0,005%. Valor esperado: **~R$ 2,01 por aposta
de R$ 6,00** (retorno ~33%). Com a combinação mais impopular possível, ~R$ 2,9 (48%) —
ainda assim, negativo.

### Regras do Bolão CAIXA

| Dezenas/aposta | Cotas | Valor do bolão | Cota mínima |
|---|---|---|---|
| 6 | 2–8 | R$ 18–60 | R$ 7,00 |
| 7 | 2–50 | R$ 42–420 | R$ 8,00 |
| 8–9 | 2–100 | C(n,6) × R$6 | R$ 8,00 |
| 10+ | 2–100 | C(n,6) × R$6 | = bolão mín./100 |

Máx. 10 apostas por recibo, todas com a mesma quantidade de dezenas; cada cota gera
recibo individual resgatável pelo próprio CPF; tarifa de serviço de até 35% em bolões
prontos/canal online.

---

## 🧪 Experimentos documentados

**Backtest dos jogos com viés** — 100 jogos ponderados por frequência histórica contra
os concursos 3080–3099 (4.000 apostas, R$ 24.000 simulados): 0 Sena, 0 Quina, 0 Quadra
(esperado ~1,7 Quadras; probabilidade de zero ~18% — resultado comum).

**Por que isso não desmente o modelo de rateio:** o rateio não altera a *probabilidade*
de acertar; altera o *valor recebido* quando se acerta. São coisas diferentes e o
projeto separa explicitamente as duas.

Os arquivos dos jogos estão na raiz: `apostas_100_jogos_vies_*.csv/.txt`.

---

## 📄 Entregáveis do pipeline (`results/`, 15 arquivos)

| Arquivo | Conteúdo |
|---|---|
| `comparacao_modalidades.csv` | Tabela completa 6–20 dezenas |
| `comparacao_estrategias.csv` | 6 estratégias em igualdade de condições |
| `valor_esperado_por_modalidade.csv` | *(novo)* EV e retorno por tamanho de aposta |
| `regras_premiacao.csv` | *(novo)* Estruturas de repartição (atual x anterior) |
| `retorno_empirico_por_ano.csv` | *(novo)* Prêmios pagos ÷ arrecadação, ano a ano |
| `popularidade_por_faixa.csv` | *(novo)* Evidência do efeito aniversário |
| `rodas_garantia_4se6.csv` | *(novo)* Rodas verificadas de 9 a 15 dezenas |
| `testes_aleatoriedade.json` | *(novo)* Bateria completa com p-valores calibrados |
| `auditoria_epocas_preco.csv` | *(novo)* Preços inferidos dos dados vs. oficial |
| `mega_da_virada_historico.csv` | *(novo)* 18 edições da Virada |
| `apostas_geradas.csv` | Carteira da estratégia recomendada |
| `simulacao_monte_carlo_carteiras.csv` | Resultados dos ≥100 mil sorteios |
| `recibos_bolao_caixa.csv` | Plano de recibos compatível com regras CAIXA |
| `participacao_bolao.csv` | Rateio de prêmios por participante |
| `relatorio_estatistico.pdf` | Relatório completo (ReportLab) |

---

## 🛠️ Stack

`Python 3.10+` · `Streamlit` · `Plotly` · `Pandas`/`NumPy` · `SciPy` · `ReportLab` ·
`Requests` · `pytest`

## 📜 Fontes de dados e normas

- **CAIXA — API oficial** `servicebus2.caixa.gov.br/portaldeloterias` (conferência e atualização)
- **Arquivo Mega** — base consolidada com dezenas, ganhadores e prêmios das 3 faixas, arrecadação e ordem de sorteio (`data/raw/`)
- **Manual de Produtos Loterias CAIXA v18** (Circular 1.093/2025) — regras de repartição vigentes
- **Portaria SEAE 43/2009**, **Portaria ME 8.061/2019**, comunicados de reajuste de 2019 e 2025
- Pesquisa prévia auditada em `pesquisa_previa_mega_sena_2026.md` (SHA-256 registrado)
- Literatura científica completa em `docs/PESQUISA_LITERATURA.md` (18 fontes)

## ⚖️ Limitações conhecidas

- Análise **descritiva, não preditiva** — atrasos e frequências não aumentam chances futuras
- O modelo de popularidade tem R² = 0,42: a maior parte da variação do número de
  ganhadores é ruído; os coeficientes são estáveis, mas a previsão individual é imprecisa
- A contagem oficial de ganhadores de quadra é sistematicamente ~1,5× o esperado por
  `N·p4` (compatível com cotas de bolão contadas como acertadores); isso é absorvido
  pelo intercepto e não afeta os coeficientes relativos
- O multiplicador de rateio é calibrado na faixa da quadra e assumido igual nas outras
  faixas (mesmo mecanismo de divisão de pote)
- Base vai até o concurso 3099; Mega da Virada (3100) ainda não ocorreu
- Regras do Bolão CAIXA podem mudar — o código valida e sinaliza via coluna `alertas`
