# Pesquisa agregada: o que a literatura diz sobre loterias e o que aplicamos aqui

Documento de apoio do projeto **Mega-Sena Analytics & Bolão Optimizer** — compilado em
30/12/2026. Reúne (a) as referências científicas que sustentam cada método
implementado, (b) as fontes normativas e de dados, e (c) o que **não** foi adotado e
por quê. Tudo o que está aqui foi verificado com os dados reais do projeto — nada foi
copiado sem teste.

---

## 1. Resumo executivo

| Pergunta | Resposta honesta (com fonte) |
|---|---|
| Sorteios passados ajudam a prever o próximo? | Não. Testes de aleatoriedade em loterias (Haigh 1997) não encontram previsibilidade; nossos próprios testes confirmam (p. 12). |
| Existe alguma vantagem real e explorável? | **Sim, uma só**: escolher combinações **impopulares** aumenta a sua parte do prêmio quando você ganha (Chernoff 1981; Stern & Cover 1989; Joe 1990; Haigh 1997; Simon 1998; Cox et al. 1998; Baker & McHale 2009). |
| Quanto vale essa vantagem? | Multiplica o valor esperado em ~1,2x–1,5x. **Nunca** torna a aposta positiva. |
| Por que o valor esperado é negativo? | A CAIXA devolve 43,79% da arrecadação em prêmios (Manual de Produtos v18). Medimos 32,8% efetivamente pagos nos 3.099 concursos. |
| Rodas/covering designs ajudam? | Garantem prêmio mínimo **se** o sorteio cair dentro do seu grupo — o que ocorre com ~0,01%. Reduzem variância, não aumentam o valor esperado. |
| Existe caso real de loteria com EV positivo? | Sim, mas por regra mal desenhada e com capital gigante: "Cash WinFall" (Massachusetts, 2005-2012) e o "comprar o pote" do 6/49 canadense (Moffitt & Ziemba 2018). |

---

## 2. Literatura que sustenta o módulo `popularidade.py`

### 2.1 A ideia central: seleção consciente (*conscious selection*)

Se os apostadores escolhessem números ao acaso, o número de ganhadores de uma faixa
seria Poisson. Como eles escolhem de forma viesada (datas, padrões, números "da
sorte"), a variância do número de ganhadores **estoura** e o prêmio de quem ganha com
uma combinação popular é diluído.

Medimos isso diretamente nos dados da Mega-Sena: o índice de dispersão de Pearson
para os ganhadores de quadra é **1.219,5** (esperado: 1,0 sob Poisson) em 2.029
concursos — evidência esmagadora de seleção consciente. É exatamente o fenômeno
descrito por Baker & McHale (2009).

### 2.2 Referências aplicadas

| Referência | O que trouxe para o projeto |
|---|---|
| **Chernoff, H. (1981)**. *How to Beat the Massachusetts Numbers Game*. Mathematical Intelligencer 3(4), 166-172. | Primeiro trabalho famoso a mostrar que números impopulares aumentam o retorno esperado. |
| **Joe, H. (1987)**. *An ordering of dependence for distributions of k-tuples, with applications to lotto games*. Canad. J. Statist. 15, 227-238. | Modelagem da distribuição de k-tuplas escolhidas (não uniforme). |
| **Joe, H. (1990)**. *A winning strategy for lotto games?* Canad. J. Statist. 18(3), 233-244. | Quantifica: o retorno esperado pode superar o custo quando o acumulado é grande, mas a variância é tão alta que levaria dezenas de milhares a milhões de anos para virar lucro com confiança. **É a base do nosso alerta de "vantagem real, mas inútil na prática".** |
| **Stern, H. S. & Cover, T. M. (1989)**. *Maximum Entropy and the Lottery*. JASA 84(408), 980-985. | Método de entropia máxima para estimar a popularidade a partir do número de ganhadores publicados — a mesma lógica que usamos (inferir escolha dos apostadores a partir dos ganhadores por faixa). |
| **Haigh, J. (1997)**. *The Statistics of the National Lottery*. JRSS-A 160, 187-206. | Duas ideias aplicadas: (a) teste de aleatoriedade por **frequência** e por **tempo de espera**; (b) combinações populares vs impopulares na UK National Lottery. |
| **Simon, J. (1998)**. *An Analysis of the Distribution of Combinations Chosen by UK National Lottery Players*. Journal of Risk and Uncertainty 17, 243-277. | Modelo de escolha do jogador e o cálculo do valor esperado do bilhete por tipo de jogador. |
| **Cox, S. J., Daniell, G. J. & Nicole, D. A. (1998)**. *Using Maximum Entropy to Double One's Expected Winnings in the UK National Lottery*. The Statistician 47(4), 629-641. | Referência para o teto realista do ganho: "dobrar o ganho esperado" é o limite, e aí a aposta ainda é negativa. Nossos dados brasileiros dão até ~1,5x. |
| **Baker, R. D. & McHale, I. G. (2009)**. *Modelling the Probability Distribution of Prize Winnings in the UK National Lottery: Consequences of Conscious Selection*. JRSS-A 172(4). | Formaliza a superdispersão do número de ganhadores e mostra que a seleção consciente é o que permite "aumentar o valor esperado escolhendo números menos populares". |
| **Polin, B. A., Ben Isaac, E. & Aharon, I. (2021)**. *Patterns in manually selected numbers in the Israeli lottery*. Judgment and Decision Making 16(4), 1039-1059. | 800 milhões de escolhas manuais: preferências estáveis por número e **efeito espacial do volante** (linhas do topo mais populares). Nos dados brasileiros, esse efeito não apareceu significativo — e nós o reportamos como descartado. |
| **Moffitt, S. D. & Ziemba, W. T. (2018)**. *Does It Pay to Buy the Pot in the Canadian 6/49 Lotto?* Wilmott / arXiv:1801.02959. | O caso limite: um sindicato que compra *todas* as combinações garante o prêmio. Só faz sentido se o prêmio acumulado superar o custo total — impossível na Mega-Sena (50 milhões de combinações × R$ 6 = R$ 300 milhões, e o prêmio é dividido). |

### 2.3 O que medimos com dados brasileiros (e é novo)

Aplicamos a metodologia a **2.029 concursos com arrecadação publicada** (2009-2026).
Estimamos o número de apostas simples em circulação pela arrecadação oficial dividida
pelo preço vigente da aposta e construímos a *taxa de rateio*:

```
taxa_de_rateio_i = ganhadores_quadra_i / (N_i · P(quadra))
```

Regressão log-linear (OLS com erros-padrão robustos HC1), variável dependente
`log(taxa_de_rateio)`:

| Variável | Coef. | t | Multiplicador por unidade |
|---|---:|---:|---:|
| dezenas ≤ 31 (datas de aniversário) | +0,1065 | 19,9 | **1,113** |
| dezenas ≤ 12 (meses do ano) | +0,1167 | 15,3 | **1,123** |
| dezenas redondas (10,20,…,60) | −0,0895 | −10,4 | 0,910 |
| pares consecutivos | −0,0374 | −4,2 | 0,962 |
| dezenas pares | −0,0163 | −3,1 | 0,984 |

R² = 0,42 · correlação fora da amostra (treino até 2019, teste 2020-2026) = 0,65 ·
mesma direção na faixa da quina (robustez). Variáveis testadas e **descartadas** por
não significativas: dezena igual ao dia/mês do sorteio (t = 1,2); repetição do
concurso anterior (t = −1,1).

Evidência sem modelo nenhum (`results/popularidade_por_faixa.csv`):

| Dezenas ≤ 31 na combinação sorteada | Taxa de rateio mediana | Concursos |
|---:|---:|---:|
| 0 | 0,671 | 17 |
| 1 | 0,720 | 153 |
| 2 | 0,842 | 451 |
| 3 | 0,967 | 698 |
| 4 | 1,097 | 493 |
| 5 | 1,372 | 183 |
| 6 | 1,651 | 34 |

Ou seja: uma combinação com todas as dezenas acima de 31 divide o prêmio com cerca de
**2,5 vezes menos gente** que uma combinação "de aniversário".

---

## 3. Aleatoriedade: o que a literatura testa e como

| Teste | Referência original | Resultado na Mega-Sena (3.099 concursos) |
|---|---|---|
| Qui-quadrado de uniformidade das dezenas | Haigh (1997) | Q corrigido = 93,62 (gl 59), p = 0,0028 → **rejeita** uniformidade perfeita. Sensível a trocas de equipamento em 30 anos; sem valor preditivo. |
| Qui-quadrado **corrigido para amostragem sem reposição** | Derivação própria do projeto (fator 59/54) | Usado no teste acima; sem a correção o p-valor é inflado. |
| Uniformidade por **posição de sorteio** (1ª a 6ª bola) | extensão de Haigh (1997) | Todos os p > 0,08 → **não rejeita**. |
| Tempo de espera geométrico | Haigh (1997) | Estatística bruta 2073,1; **nula simulada = 2070,4**; p empírico 0,29 → não rejeita. *(O p nominal do qui-quadrado seria 0,0000 — a calibração por Monte Carlo é essencial: as esperas das 60 dezenas são dependentes.)* |
| Distribuição da soma das 6 dezenas | — | p empírico 0,41 (chi2 exato por programação dinâmica). |
| Persistência "mão quente" (top-6 dos últimos 200 concursos) | Haigh (1997); Clotfelter & Cook (1993) | 0,629 acertos/sorteio vs 0,600 esperados; p = 0,031 **sem** correção e p = 0,092 com Bonferroni → não rejeita. |
| Dezenas "atrasadas" | crença popular | 0,579 vs 0,600; p = 0,30 → não rejeita. |

Conclusão registrada no projeto: **os sorteios são compatíveis com aleatoriedade; os
apostadores não**. É essa assimetria — e só ela — que gera a única vantagem
matematicamente defensável.

---

## 4. Combinatória das rodas (*covering* e *lotto designs*)

| Referência | Uso no projeto |
|---|---|
| **Bate, J. A. & van Rees, G. H. J. (1998)**. *Lotto Designs*. JCMCC 28, 15-39. | Definição formal de L(n,k,p,t) e o problema de minimizar bilhetes com garantia. |
| **Snook, M. (2008)**. *Losing Lotto, a mathematical approach*. University of Canterbury. | Limites superiores e inferiores para lotto designs aplicados a uma loteria real (Nova Zelândia). |
| **La Jolla Covering Repository** (covering designs C(v,k,t)). | Padrão de referência para conferir as capas geradas. |
| **Schönheim, J. (1964)**. *On coverings*. | Limite inferior `L(v,k,t) ≥ ceil(v/k · L(v-1,k-1,t-1))` — implementado em `roda.limite_schonheim`. |

Implementado em `modules/roda.py`: lazy greedy (a função de cobertura é submodular),
limpeza de blocos redundantes, **verificação exaustiva** de todos os C(v,m) cenários e
cálculo do limite inferior. Resultados verificados:

| Pool | Garantia | Jogos | Custo | Cenários verificados | P(atingir o pool) |
|---:|---|---:|---:|---:|---:|
| 9 | 4 se 6 | 3 | R$ 18 | 84 | 0,000168% |
| 10 | 4 se 6 | 3 | R$ 18 | 210 | 0,000419% |
| 12 | 4 se 6 | 6 | R$ 36 | 924 | 0,001846% |
| 13 | 4 se 6 | 12 | R$ 72 | 1.716 | 0,003428% |
| 14 | 4 se 6 | 18 | R$ 108 | 3.003 | 0,005998% |
| 15 | 4 se 6 | 24 | R$ 144 | 5.005 | 0,009997% |

A coluna "P(atingir o pool)" é o que os sites de "sistema infalível" nunca mostram.

---

## 5. Regras oficiais e preços (fontes normativas)

| Documento | O que dá |
|---|---|
| **Manual de Produtos Loterias CAIXA v18** — Circular CAIXA Loterias nº 1.093, de 05/09/2025 (DOU 12/09/2025) | Estrutura **atual**: prêmio bruto 43,79% da arrecadação; 40% sena; 13% quina; 15% quadra; 22% acumulado para concursos de final 0 e 5; 10% reserva da Mega da Virada. |
| **Portaria SEAE nº 43, de 29/09/2009** | Estrutura **anterior** (2009-2025): 46% de prêmio bruto; 35/19/19/22/5. |
| **Portaria ME nº 8.061, de 31/10/2019** | Reajuste de preços: aposta simples da Mega-Sena de R$ 3,50 para R$ 4,50 (concurso 2207, 13/11/2019). |
| **Comunicado CAIXA Loterias de 03/07/2025** | R$ 6,00 a partir do concurso 2887 (10/07/2025); aposta de 20 dezenas: R$ 232.560,00. |
| **Tabela oficial de chances** (6 dezenas) | 1 em 50.063.860 (sena) · 1 em 154.518 (quina) · 1 em 2.332 (quadra) · 1 em 2.298 (qualquer prêmio). |

### Auditoria cruzada feita pelo projeto

* **Preços:** pontos de mudança detectados **nos próprios dados** (arrecadação ÷
  bilhetes estimados por ganhadores de quadra) caem em 1707 (23/05/2015 → R$ 3,50),
  2207 (13/11/2019 → R$ 4,50), 2594 (20/05/2023 → R$ 5,00) e 2875-2887 (jul/2025 →
  R$ 6,00). Coincide com as portarias oficiais — ver `results/auditoria_epocas_preco.csv`.
* **Retorno ao apostador:** soma de prêmios pagos ÷ arrecadação = **32,8%** nos 2.030
  concursos medidos — compatível com o "prêmio líquido 32,2%" divulgado pela própria
  CAIXA quando do imposto de renda de 13,8%.
* **Probabilidades:** `modules/probabilidades.py` confere com a tabela oficial em todas
  as 15 modalidades (6 a 20 dezenas).

---

## 6. Casos reais de loteria com valor esperado positivo (para entender o limite)

* **Cash WinFall (Massachusetts, 2005-2012)**: quando o prêmio acumulado passava de
  ~US$ 2 milhões sem ganhador, o regra do estado fazia o excedente "rolar" para as
  faixas menores (quina/quadra), tornando a aposta de valor esperado positivo. Um
  sindicato investiu ~US$ 17 milhões e lucrou. Encerrado em 2012 por mudança da regra.
* **"Comprar o pote" (Moffitt & Ziemba 2018)**: comprar todas as combinações só é
  positivo quando o acumulado supera o custo total e a chance de divisão é baixa.
* **Por que não acontece na Mega-Sena**: R$ 300 milhões para comprar todas as
  combinações; a probabilidade de ter de dividir com centenas de outros acertadores
  em um concurso especial é alta; e a regra brasileira de repartição (35% da
  arrecadação) não transfere o acumulado para as faixas menores.

---

## 7. O que este projeto deliberadamente NÃO faz

* Não afirma que frequência histórica, atraso ou repetição prevê o próximo sorteio.
  Nossa própria bateria de testes walk-forward mostra que não prevê.
* Não vende "sistema", "método" ou "fórmula". Os geradores são descritos pelo que
  fazem: aleatoriedade controlada e cobertura combinatória.
* Não usa o qui-quadrado nominal em estatísticas cuja distribuição nula não é
  qui-quadrado (ver calibração Monte Carlo dos testes de espera e soma).
* Não extrapola o modelo de popularidade para o canto do espaço que não foi observado
  (por isso existe o "modo conservador" na busca por combinações impopulares).

---

## 8. Fontes consultadas nesta rodada de pesquisa

1. CAIXA — Loterias, Manual de Produtos v18 / Circular 1.093/2025 — `caixa.gov.br/Downloads/loterias-manual-de-produtos/MANUAL_DE_PRODUTOS_v18.pdf`
2. Portaria SEAE nº 43/2009 — `normasbrasil.com.br/norma/portaria-43-2009_213072.html`
3. Agência Brasil (10/11/2019) — reajuste para R$ 4,50 — `agenciabrasil.ebc.com.br/economia/noticia/2019-11/apostar-na-loteria-fica-mais-caro-mega-sena-vai-custar-r-450`
4. G1 (10/07/2025) — reajuste para R$ 6,00 — `g1.globo.com/loterias/mega-sena/noticia/2025/07/10/`
5. Estadão (06/12/2024) — composição da arrecadação, 43,35-43,79% — `estadao.com.br/einvestidor/loterias/mega-sena-arrecadacao-como-funciona/`
6. iG Economia (28/03/2026) — percentuais atuais por faixa — `economia.ig.com.br/2026-03-28/entenda-como-sao-divididos-os-premios-da-loteria.html`
7. Arquivo Mega — base consolidada dos 3.099 concursos — `arquivomega.com.br/megasena/concursos`
8. API oficial CAIXA — `servicebus2.caixa.gov.br/portaldeloterias/api/megasena/{concurso}`
9. DOI 10.1111/j.1467-985x.2009.00599.x — Baker & McHale (2009)
10. DOI 10.1080/01621459.1989.10478862 — Stern & Cover (1989)
11. `webpages.charlotte.edu/imsonin/Lottery.pdf` — Cox, Daniell & Nicole (1998)
12. DOI 10.2307/3315454 — Joe (1990)
13. DOI 10.1023/A:1007786901776 — Simon (1998)
14. DOI 10.1111/1467-985x.00056 — Haigh (1997)
15. `cambridge.org/core/.../patterns-in-manually-selected-numbers-in-the-israeli-lottery.pdf` — Polin et al. (2021)
16. arXiv:1801.02959 — Moffitt & Ziemba (2018)
17. `combinatorialpress.com/article/jcmcc/Volume%20028/vol-28-paper%202.pdf` — Bate & van Rees (1998)
18. `thelotteryinstitute.tripod.com/wheels.htm` — definições de covering/wheels e La Jolla Covering Repository
