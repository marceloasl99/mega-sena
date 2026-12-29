# 🎯 Mega-Sena Analytics & Bolão Optimizer

Toolkit completo de **análise estatística, planejamento financeiro e otimização combinatória**
para a Mega-Sena — dados reais do histórico oficial (concursos 1–3099), testes estatísticos
rigorosos, simulação Monte Carlo, regras oficiais do Bolão CAIXA e um app web standalone.

> ⚠️ **Não afiliado à CAIXA.** Ferramenta educacional. Frequências históricas **não alteram**
> a probabilidade de sorteios futuros justos. Aposte com responsabilidade.

---

## 📦 Conteúdo do repositório

```
mega/
├── mega-sena-analytics/              # Projeto Python completo (dashboard + pipeline + testes)
│   ├── dashboard.py                  #   Dashboard Streamlit — 9 páginas interativas
│   ├── gerar_entregaveis.py          #   Pipeline CLI → results/ (CSVs, JSON, PDF)
│   ├── pesquisa_previa_mega_sena_2026.md  # Pesquisa-base (fonte das frequências auditadas)
│   ├── requirements.txt
│   ├── README.md                     #   Documentação detalhada do subprojeto
│   ├── modules/                      #   8 módulos analíticos (ver abaixo)
│   ├── tests/                        #   22 testes pytest
│   ├── data/                         #   Base histórica tratada (3.099 concursos)
│   └── results/                      #   Entregáveis gerados
├── mega-sena-bolao-optimizer.html    # 🌐 App web standalone (sem dependências, 1 arquivo)
├── apostas_100_jogos_vies_historico.*        # Experimento: 100 jogos c/ viés (base 1–3099)
├── apostas_100_jogos_vies_sem_ultimos20.*    # Experimento: 100 jogos c/ viés (base 1–3079)
├── analises.txt                      # Anotações de análise
├── prompt.txt                        # Prompt original de especificação
└── pesquisa_previa_mega_sena_2026.md # Cópia da pesquisa-base na raiz
```

---

## 🚀 Quick start

### App web (zero instalação)

Abra `mega-sena-bolao-optimizer.html` direto no navegador — ou sirva localmente:

```bash
python -m http.server 8000
# → http://localhost:8000/mega-sena-bolao-optimizer.html
```

**5 abas:** Simular (valor → jogos prontos), Estatística (frequências reais embutidas),
Guia (como apostar online, Mega da Virada, regras de bolão), Bolões (orçamento +
participantes → cotas/rateio) e Modalidades (6–20 dezenas). Exporta PDF/TXT/CSV/JSON
e persiste dados em `localStorage`.

### Projeto Python

```bash
cd mega-sena-analytics
pip install -r requirements.txt

streamlit run dashboard.py        # dashboard interativo → localhost:8501
python gerar_entregaveis.py       # regenera results/ (CSV + PDF)
python -m modules.coleta_dados --atualizar   # atualiza histórico via API CAIXA
pytest tests/                     # 22 testes
```

---

## 🧮 O que o projeto faz

| Módulo | Função |
|---|---|
| `probabilidades.py` | Probabilidades exatas (hipergeométrica), preço por modalidade, valor esperado |
| `combinatoria.py` | Cobertura de dezenas/pares/trincas, sobreposição entre apostas |
| `analise_estatistica.py` | Qui-quadrado sem reposição, Bonferroni/BH, Monte Carlo de uniformidade, janelas temporais |
| `gerador_apostas.py` | 6 estratégias: aleatória, histórico completo/recente, mista, diversificação, otimização |
| `otimizador.py` | Cenários A–F por orçamento + recomendação automática com parecer técnico |
| `simulador.py` | Monte Carlo vetorizado (≥100 mil sorteios) com IC95% e variáveis controladas |
| `bolao.py` | Regras oficiais Bolão CAIXA, recibos, rateio de prêmios, PDF (ReportLab) |
| `coleta_dados.py` | Download/validação do histórico (API CAIXA + auditoria vs. pesquisa prévia) |

### Resultados-chave (histórico 1–3099)

- P(Sena) = **1/50.063.860** por jogo simples — **idêntica para qualquer combinação**
- Teste qui-quadrado corrigido: Q = 93,62 (gl=59), p = 0,0028 → rejeita uniformidade perfeita
  no passado, **sem implicação preditiva**
- Top frequentes: 10 (365), 53 (352), 05 (337) · Bottom: 26 (250), 21 (262)
- Comparação de estratégias: **todas empatam em P(Sena)** — diferem só em cobertura
  descritiva (dezenas/pares) e sobreposição

---

## 🎰 Mega da Virada 2026 (concurso 3100)

- **Prêmio estimado:** ~R$ 1 bilhão · **Sorteio:** 01/01/2027 às 11h
- Apostas até 31/12 22h (bolões digitais até 01/01 9h)
- Onde: app **Loterias CAIXA** ou `loteriasonline.caixa.gov.br` (CPF + Pix/cartão)

### Bolão CAIXA (regras verificadas em 29/12/2026)

| Dezenas | Cotas | Bolão | Cota mín. |
|---|---|---|---|
| 6 | 2–8 | R$ 18–60 | R$ 7 |
| 7 | 2–50 | R$ 42–420 | R$ 8 |
| 8–9 | 2–100 | C(n,6)×R$6 | R$ 8 |
| 10+ | 2–100 | C(n,6)×R$6 | bolão mín./100 |

Máx. 10 apostas/recibo, mesma qtd. de dezenas por recibo, tarifa até 35% online.

---

## 📊 Experimento documentado (backtest)

Dois lotes de 100 jogos com viés de frequência histórica foram simulados nos
concursos 3080–3099 (**4.000 apostas, R$ 24.000**):

- **0 Quadras / 0 Quinas / 0 Senas** — esperado ~1,7 Quadras; resultado dentro do previsto
- Conclusão honesta: em 4.000 apostas não há poder estatístico para distinguir viés de
  aleatoriedade — o projeto documenta isso explicitamente

---

## 🧪 Qualidade

- 22 testes pytest (probabilidades, combinatória, orçamento, bolão, otimizador)
- Pipeline reproduzível com seed fixa; dados auditados com SHA-256
- Divergências da fonte secundária documentadas (8 × ±1 aparição)

## ⚖️ Limitações

- Análise **descritiva**, não preditiva — sorteios são independentes
- Atraso/frequência/padrões **não aumentam** a probabilidade do próximo concurso
- Regras CAIXA podem mudar — o código valida e sinaliza via coluna `alertas`
