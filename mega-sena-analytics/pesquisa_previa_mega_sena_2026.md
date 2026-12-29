# Pesquisa prévia — histórico, estatística e bolão da Mega-Sena

**Data da pesquisa:** 29 de dezembro de 2026  
**Último concurso regular considerado:** 3099, sorteado em 15/12/2026  
**Próximo concurso especial:** Mega da Virada 2026, concurso 3100, programado para 01/01/2027  
**Escopo:** levantamento exploratório para orientar uma análise estatística reproduzível e a montagem de um bolão de aproximadamente R$ 200 para quatro pessoas.

> **Nota de rigor:** este é um relatório de pesquisa prévia, não uma auditoria estatística definitiva. A tabela de frequências foi consultada em uma fonte secundária que declara calcular os números a partir dos resultados publicados pela CAIXA, e conferida com outra página estatística. O histórico bruto completo também foi localizado em PDF. Nesta etapa, não consegui baixar e reprocessar automaticamente o arquivo bruto da CAIXA; portanto, a tabela deve ser reproduzida a partir da base concurso a concurso antes de uma conclusão final sobre eventual viés.

---

## 1. Resumo executivo

1. A Mega-Sena começou em **11/03/1996**. Até o concurso 3099, de **15/12/2026**, há **3.099 concursos** na série histórica consultada.
2. Em cada concurso são sorteadas seis dezenas distintas entre 01 e 60. Assim, a probabilidade teórica de uma dezena específica aparecer em um concurso é **6/60 = 10%**.
3. A frequência média esperada por dezena em 3.099 concursos é **309,9 aparições**.
4. Na tabela consultada, a dezena **10** aparece **365 vezes** e a dezena **26**, **250 vezes**. A diferença é de **115 aparições**, ou aproximadamente **3,71 pontos percentuais dos concursos**.
5. A frequência observada não altera a probabilidade do próximo concurso: em um sorteio justo, todas as dezenas continuam com 10% de chance individual de estar entre as seis sorteadas.
6. A amplitude 365–250 é suficientemente interessante para justificar testes estatísticos formais, validação independente dos dados e simulação Monte Carlo. Não prova, por si só, favorecimento de bolas, defeito de equipamento ou previsibilidade.
7. Para R$ 200, com aposta simples de R$ 6, cabem **33 combinações simples distintas**, custando R$ 198. Quatro pessoas contribuiriam com R$ 49,50 cada, antes de eventual tarifa de serviço do Bolão CAIXA.
8. Atenção operacional: o Bolão CAIXA informa limite de até 10 apostas por bolão e exige que as apostas de um mesmo bolão tenham a mesma quantidade de números. Portanto, 33 jogos simples devem ser divididos em mais de um recibo de bolão oficial.

## 2. Situação do calendário da Mega da Virada 2026

A CAIXA informa que a Mega da Virada 2026 será o **concurso 3100**, com sorteio às **11h de 01/01/2027**. A comercialização das apostas encerra às **22h de 31/12/2026**. A estimativa oficial divulgada em novembro de 2026 era superior a **R$ 1 bilhão**.

Por ser concurso especial, o prêmio principal não acumula: se não houver ganhador na Sena, o valor é destinado à faixa seguinte, conforme as regras do concurso. A distribuição divulgada pela CAIXA para a Mega da Virada é 90% para a Sena, 5% para a Quina e 5% para a Quadra, dentro do valor destinado à premiação.

**Fontes oficiais:**
- [Comunicados Importantes — Loterias CAIXA: Mega da Virada 2026](https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx)
- [CAIXA Notícias — Prêmio da Mega da Virada 2026 deve ultrapassar R$ 1 bilhão, 03/11/2026](https://caixanoticias.caixa.gov.br/Paginas/Not%C3%ADcias/2026/11-NOVEMBRO/Premio-da-Mega-da-Virada-2026-deve-ultrapassar-R-1-bilhao.aspx)
- [Cronograma oficial CAIXA — dezembro de 2026 (PDF)](https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_12_dezembro_2026.pdf)

## 3. Regras matemáticas e probabilidades oficiais

A CAIXA informa que a aposta mínima seleciona seis dezenas entre 60 e custa **R$ 6,00**. A quantidade total de combinações possíveis é:

\[
\binom{60}{6}=50.063.860
\]

Probabilidades oficiais para uma aposta simples de seis números:

| Faixa | Probabilidade aproximada | Chance em uma aposta simples |
|---|---:|---:|
| Sena (6 acertos) | 1 em 50.063.860 | 0,000001997% |
| Quina (5 acertos) | 1 em 154.518 | 0,000647% |
| Quadra (4 acertos) | 1 em 2.332 | 0,04288% |

A chance individual de uma dezena específica entrar no sorteio é:

\[
P(\text{dezena específica})=\frac{6}{60}=0,10=10\%
\]

A frequência histórica esperada por dezena em `N` concursos é `N × 0,10`. Para `N = 3.099`:

\[
3.099\times0,10=309,9
\]

A frequência passada é uma estatística descritiva. Ela não “carrega” uma dezena para o sorteio seguinte: sob o modelo de sorteio uniforme e independente, cada dezena continua com 10% de chance de aparecer em cada novo concurso.

**Fonte oficial:** [Portal Loterias CAIXA — Mega-Sena](https://loterias.caixa.gov.br/Paginas/mega-sena.aspx), seções “Como jogar”, “Bolão” e “Probabilidade”.

## 4. Frequência histórica das 60 dezenas

A tabela abaixo reproduz a contagem publicada pela página estatística consultada, atualizada após o concurso 3099. A própria página declara que a contagem utiliza os resultados publicados pela CAIXA, do concurso 1 ao 3099.

| Ranking | Dezena | Aparições | % dos 3.099 concursos | Diferença para média 309,9 |
|---:|---:|---:|---:|---:|
| 1 | 10 | 365 | 11,8% | +55,1 |
| 2 | 53 | 352 | 11,4% | +42,1 |
| 3 | 05 | 337 | 10,9% | +27,1 |
| 4 | 37 | 336 | 10,8% | +26,1 |
| 5 | 27 | 334 | 10,8% | +24,1 |
| 6 | 33 | 333 | 10,7% | +23,1 |
| 7 | 17 | 331 | 10,7% | +21,1 |
| 8 | 30 | 331 | 10,7% | +21,1 |
| 9 | 38 | 331 | 10,7% | +21,1 |
| 10 | 43 | 329 | 10,6% | +19,1 |
| 11 | 04 | 328 | 10,6% | +18,1 |
| 12 | 44 | 328 | 10,6% | +18,1 |
| 13 | 32 | 327 | 10,6% | +17,1 |
| 14 | 35 | 327 | 10,6% | +17,1 |
| 15 | 42 | 327 | 10,6% | +17,1 |
| 16 | 11 | 326 | 10,5% | +16,1 |
| 17 | 23 | 326 | 10,5% | +16,1 |
| 18 | 34 | 326 | 10,5% | +16,1 |
| 19 | 28 | 323 | 10,4% | +13,1 |
| 20 | 16 | 322 | 10,4% | +12,1 |
| 21 | 46 | 321 | 10,4% | +11,1 |
| 22 | 56 | 320 | 10,3% | +10,1 |
| 23 | 54 | 319 | 10,3% | +9,1 |
| 24 | 36 | 318 | 10,3% | +8,1 |
| 25 | 06 | 317 | 10,2% | +7,1 |
| 26 | 13 | 316 | 10,2% | +6,1 |
| 27 | 41 | 315 | 10,2% | +5,1 |
| 28 | 49 | 313 | 10,1% | +3,1 |
| 29 | 51 | 312 | 10,1% | +2,1 |
| 30 | 24 | 310 | 10,0% | +0,1 |
| 31 | 02 | 309 | 10,0% | -0,9 |
| 32 | 52 | 309 | 10,0% | -0,9 |
| 33 | 14 | 307 | 9,9% | -2,9 |
| 34 | 25 | 306 | 9,9% | -3,9 |
| 35 | 29 | 306 | 9,9% | -3,9 |
| 36 | 08 | 304 | 9,8% | -5,9 |
| 37 | 58 | 303 | 9,8% | -6,9 |
| 38 | 01 | 302 | 9,7% | -7,9 |
| 39 | 50 | 302 | 9,7% | -7,9 |
| 40 | 20 | 300 | 9,7% | -9,9 |
| 41 | 45 | 300 | 9,7% | -9,9 |
| 42 | 60 | 300 | 9,7% | -9,9 |
| 43 | 39 | 299 | 9,6% | -10,9 |
| 44 | 09 | 298 | 9,6% | -11,9 |
| 45 | 19 | 298 | 9,6% | -11,9 |
| 46 | 40 | 296 | 9,6% | -13,9 |
| 47 | 47 | 296 | 9,6% | -13,9 |
| 48 | 57 | 296 | 9,6% | -13,9 |
| 49 | 59 | 296 | 9,6% | -13,9 |
| 50 | 18 | 295 | 9,5% | -14,9 |
| 51 | 48 | 290 | 9,4% | -19,9 |
| 52 | 07 | 289 | 9,3% | -20,9 |
| 53 | 31 | 287 | 9,3% | -22,9 |
| 54 | 12 | 286 | 9,2% | -23,9 |
| 55 | 03 | 285 | 9,2% | -24,9 |
| 56 | 22 | 282 | 9,1% | -27,9 |
| 57 | 15 | 276 | 8,9% | -33,9 |
| 58 | 55 | 265 | 8,6% | -44,9 |
| 59 | 21 | 262 | 8,5% | -47,9 |
| 60 | 26 | 250 | 8,1% | -59,9 |

### Checagem interna da tabela

A soma das aparições das 60 dezenas é **18.594**, exatamente igual a `3.099 concursos × 6 dezenas por concurso`. Isso é uma checagem de consistência aritmética da tabela, mas não substitui a conferência concurso a concurso com o arquivo bruto.

**Fonte da tabela:** [IA da Loteria — números mais sorteados da Mega-Sena, atualizada após o concurso 3099](https://www.iadaloteria.com.br/estatisticas/mega-sena/numeros-mais-sorteados).  
**Conferência adicional dos extremos:** [Portal de Loterias — estatísticas da Mega-Sena](https://www.portaldeloterias.com.br/megasena/estatisticas) e [LotoLoterias — estatísticas](https://lotoloterias.com/mega-sena/estatisticas/).

## 5. O tamanho da diferença: leitura estatística inicial

Com 3.099 concursos:

- Média esperada por dezena: **309,9** aparições.
- Desvio-padrão marginal esperado para a contagem de uma dezena, sob sorteios independentes e uniformes: aproximadamente **16,70**.
- Dezena 10: `365`, ou **+55,1** em relação à média, aproximadamente **+3,30 desvios-padrão**.
- Dezena 26: `250`, ou **−59,9** em relação à média, aproximadamente **−3,59 desvios-padrão**.
- Diferença entre os extremos: **115 aparições**.

A fonte estatística observa que 54 das 60 dezenas estão dentro de aproximadamente dois desvios-padrão da média e seis estão fora: 10, 53, 15, 21, 26 e 55. Para 60 variáveis, encontrar algumas contagens fora de uma faixa de dois desvios-padrão não é, isoladamente, prova de anomalia: é necessário levar em conta que foram examinadas 60 dezenas ao mesmo tempo.

### Checagem binomial exploratória

Para uma dezena fixa, se os concursos forem independentes e uniformes, sua contagem em `N=3.099` concursos segue marginalmente uma distribuição Binomial com `n=3.099` e `p=0,10`.

Usando essa distribuição como triagem exploratória:

- Probabilidade de uma dezena previamente especificada aparecer **365 vezes ou mais**: aproximadamente **0,000693**.
- Probabilidade de uma dezena previamente especificada aparecer **250 vezes ou menos**: aproximadamente **0,000127**.
- Aplicando Bonferroni a 60 dezenas em teste unilateral, os valores ajustados aproximados seriam **0,0416** para o extremo alto e **0,0076** para o extremo baixo.
- Se a hipótese for bilateral para cada uma das 60 dezenas (120 caudas), os valores ajustados aproximados seriam **0,0831** para o extremo alto e **0,0152** para o extremo baixo.

**Como interpretar:** o resultado da dezena 26 merece atenção estatística mesmo após uma correção conservadora simples; o extremo alto da dezena 10 é menos forte após correção bilateral. Isso não significa que a dezena 26 esteja “devendo” nem que a dezena 10 continuará saindo mais. O teste é retrospectivo, depende da validação dos dados e não identifica a causa da diferença. A análise definitiva deve incluir um teste global e uma simulação que preserve exatamente seis dezenas distintas por concurso.

## 6. Frequências recentes: os rankings mudam conforme a janela

A fonte estatística disponibiliza cortes recentes que ajudam a mostrar por que “quente” e “fria” dependem do período escolhido.

### Últimos 100 concursos — do 3000 ao 3099

- Maior frequência: **30**, com 17 aparições.
- Em seguida: **17, 27, 43 e 58**, com 15 aparições cada.
- Menor frequência: **26**, com 3 aparições.
- Frequência média esperada em 100 concursos: **10 aparições por dezena**.

### Últimos 12 meses — concursos 2952 a 3099 (148 concursos)

- Maior frequência: **06**, com 23 aparições.
- Em seguida: **27 e 58**, com 22 cada.
- Menor frequência: **34**, com 6 aparições; **26**, com 7.
- Frequência média esperada em 148 concursos: **14,8 aparições por dezena**.

Observe a troca de líderes: no histórico completo, a dezena 10 lidera; nos últimos 100 concursos, a 30 lidera; nos últimos 12 meses, a 06 lidera. Isso demonstra que o ranking depende da janela e que escolher uma janela depois de observar os dados pode produzir narrativas enganosas.

Fonte: [IA da Loteria — seções “Últimos 100 concursos” e “Últimos 12 meses”](https://www.iadaloteria.com.br/estatisticas/mega-sena/numeros-mais-sorteados).

## 7. Dezenas mais atrasadas no concurso 3099

Após o concurso 3099, a página consultada lista:

| Dezena | Concursos sem aparecer |
|---:|---:|
| 26 | 52 |
| 56 | 41 |
| 15 | 39 |
| 45 | 28 |
| 52 | 28 |
| 55 | 24 |
| 02 | 22 |
| 07 | 21 |
| 05 | 20 |
| 41 | 20 |

O atraso é uma descrição do histórico. Para uma dezena específica, a chance de sair no próximo concurso continua em 10%, independentemente de estar há 1 ou 52 concursos sem aparecer. Uma sequência de ausências é possível sob aleatoriedade; a pergunta estatística relevante é se o maior atraso observado entre todas as 60 dezenas é compatível com uma simulação do processo completo.

Fonte: [Bicho — estatísticas e atrasos da Mega-Sena](https://bicho.app.br/mega-sena/estatisticas/) e tabela de atrasos da [IA da Loteria](https://www.iadaloteria.com.br/estatisticas/mega-sena/numeros-mais-sorteados).

## 8. Divergências encontradas entre páginas estatísticas

Foi encontrada uma divergência que precisa ser tratada com cuidado:

- A página da IA da Loteria, com 3.099 concursos do 1 ao 3099, informa: dezena 10 = 365; dezena 53 = 352; dezena 26 = 250.
- A página Bicho informa que usa **3.034 concursos, do concurso 66 ao 3099** (não a série completa desde o concurso 1), e apresenta: dezena 10 = 360; dezena 53 = 346; dezena 26 = 247.

A diferença no número de observações é explicada, ao menos em parte, pelo fato de a página Bicho iniciar no concurso 66. Por isso, seus números não devem ser comparados diretamente com a série completa de 3.099 concursos. A página Bicho também menciona um qui-quadrado com `p = 0,02`, mas a descrição pública resumida não basta para validar a especificação do teste nem a correção de múltiplas comparações. Esse p-valor deve ser tratado como uma pista a conferir, não como resultado estabelecido.

**Conclusão metodológica:** usar como base-alvo os concursos 1 a 3099; não misturar estatísticas que comecem em concursos diferentes; e recalcular todas as métricas a partir de um único arquivo versionado.

Fontes:
- [IA da Loteria — série completa 1 a 3099](https://www.iadaloteria.com.br/estatisticas/mega-sena/numeros-mais-sorteados)
- [Bicho — estatística baseada nos concursos 66 a 3099](https://bicho.app.br/mega-sena/estatisticas/)

## 9. Histórico bruto e fontes de dados

### Fonte oficial da regra e dos resultados

- [Loterias CAIXA — Mega-Sena](https://loterias.caixa.gov.br/Paginas/mega-sena.aspx): regras, preços, probabilidades, Bolão, premiação e regulamento da modalidade.
- [Comunicados Importantes — CAIXA](https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx): comunicado específico da Mega da Virada 2026.

### Arquivo de resultados históricos

- [Arquivo Mega — PDF com os 3.099 concursos, do concurso 1 ao 3099](https://arquivomega.com.br/megasena/download/megasena-todos-os-resultados.pdf). O documento identifica o concurso 3099 como sorteado em 15/12/2026 e o concurso 1 em 11/03/1996, declarando como fonte os resultados da CAIXA.
- [Arquivo Mega — página de concursos e downloads](https://arquivomega.com.br/megasena/concursos): disponibiliza arquivos históricos em formatos de planilha/CSV e informações por concurso.
- [LotoGestão — dados abertos](https://lotogestao.com.br/dados-abertos/): oferece CSV, JSON e metadados versionados. Na consulta realizada, a versão publicada para Mega-Sena era `4ca74b25d974d8de`, com 3.091 concursos até 26/11/2026; portanto, não cobre os oito concursos mais recentes até o 3099 e deve ser atualizada antes do relatório final.

### Resultado mais recente

O concurso 3099 ocorreu em 15/12/2026 e sorteou **28 – 30 – 33 – 43 – 51 – 57**. O histórico do concurso 1 ao 3099 e o calendário especial estão documentados nas fontes acima.

Fonte adicional de conferência do concurso 3099: [CAIXA — transmissão oficial do sorteio de 15/12/2026](https://www.youtube.com/watch?v=nyKLwEVK67I).

## 10. Implicações práticas para o bolão de R$ 200 / quatro pessoas

### Cenário simples: 33 apostas diferentes de seis dezenas

- Preço oficial da aposta simples: R$ 6.
- 33 apostas: `33 × R$ 6 = R$ 198`.
- Saldo dos R$ 200: R$ 2.
- Divisão igualitária: R$ 49,50 por participante, antes de eventuais tarifas.

Se as 33 combinações de seis dezenas forem todas diferentes, a chance do bolão acertar a Sena é:

\[
\frac{33}{50.063.860}\approx\frac{1}{1.517.087}
\]

Isso é cerca de 33 vezes a chance de uma aposta simples, porque o grupo comprou 33 combinações distintas. A escolha de dezenas quentes, frias, equilibradas ou aleatórias não altera essa probabilidade quando o número de combinações distintas é o mesmo.

### Como repartir em recibos oficiais de Bolão CAIXA

A página oficial informa, para apostas de seis números:

- Bolão com mínimo de R$ 18 e máximo de R$ 60;
- cota mínima de R$ 7;
- de 2 a 8 cotas;
- até 10 apostas no recibo;
- em um mesmo bolão, todas as apostas precisam ter a mesma quantidade de números;
- pode haver tarifa de serviço adicional de até 35% sobre o valor da cota em bolões organizados pelas lotéricas ou disponibilizados no canal online.

Uma divisão operacional possível para 33 apostas simples, com quatro cotas em cada recibo, seria:

| Recibo | Apostas simples | Valor do bolão | Valor por cota (4 pessoas) |
|---|---:|---:|---:|
| Bolão 1 | 9 | R$ 54 | R$ 13,50 |
| Bolão 2 | 9 | R$ 54 | R$ 13,50 |
| Bolão 3 | 9 | R$ 54 | R$ 13,50 |
| Bolão 4 | 6 | R$ 36 | R$ 9,00 |
| **Total** | **33** | **R$ 198** | **R$ 49,50 por pessoa** |

Essa estrutura atende aos limites da tabela da CAIXA para bolões de seis dezenas, desde que o atendente confirme a disponibilidade e as condições no momento do registro. Cada participante deve guardar os comprovantes de suas cotas. Antes de pagar, confirmar o valor final com qualquer tarifa de serviço; se a taxa for aplicada, R$ 200 podem não ser suficientes para manter os 33 jogos.

**Importante:** a CAIXA permite até 10 apostas por bolão e exige a mesma quantidade de dezenas em todas as apostas daquele recibo. Assim, não se deve presumir que seja possível registrar 33 jogos simples em um único recibo de bolão.

Fonte: [Portal Loterias CAIXA — tabela e condições do Bolão](https://loterias.caixa.gov.br/Paginas/mega-sena.aspx#bolao) (seção “Bolão”; tabela de quantidade de números, apostas, cotas e valores).

## 11. O que esta pesquisa ainda não resolveu

Os resultados abaixo ainda precisam de processamento a partir do histórico bruto, e não devem ser tratados como fatos concluídos neste documento:

1. Teste global de uniformidade com modelagem correta da seleção de seis números sem reposição.
2. Simulações Monte Carlo de históricos com exatamente 3.099 concursos, seis dezenas distintas por concurso e 60 frequências agregadas.
3. Distribuição da amplitude entre a dezena mais frequente e a menos frequente em históricos simulados.
4. Correção de múltiplos testes por Bonferroni e Benjamini-Hochberg, aplicada às 60 frequências e a quaisquer janelas temporais pré-especificadas.
5. Estabilidade dos rankings em janelas de 20, 10, 5 e 3 anos, com períodos fixados antes de olhar os resultados.
6. Frequência de pares e trincas, incluindo a correção pelo grande número de combinações examinadas.
7. Distribuições de pares/ímpares, baixas/altas, soma, amplitude e consecutivos comparadas às distribuições teóricas ou simuladas.
8. Verificação de possíveis alterações de procedimento, equipamento, bolas e local de sorteio ao longo das três décadas, caso se pretenda discutir uma hipótese de viés físico.
9. Reprodução independente da tabela completa de frequências a partir de CSV ou JSON versionado e confrontado com a CAIXA.

## 12. Recomendações para a próxima etapa analítica

A próxima análise deve seguir esta ordem:

1. Obter a base completa concurso a concurso e arquivar uma cópia imutável com data, URL e hash SHA-256.
2. Validar 3.099 concursos, seis dezenas distintas por concurso, universo 01–60, ausência de duplicatas e soma total de 18.594 dezenas sorteadas.
3. Recalcular as frequências das 60 dezenas a partir dos registros brutos e comparar com a tabela desta pesquisa.
4. Executar testes marginais binomiais e um teste global adequado à amostragem de seis dezenas sem reposição.
5. Simular pelo menos 100.000 históricos com a mesma estrutura dos sorteios reais e obter a distribuição da maior frequência, menor frequência e amplitude máxima-mínima.
6. Fazer análises por período com janelas definidas previamente, para reduzir a seleção oportunista de períodos.
7. Avaliar pares, trincas e padrões somente com correções de multiplicidade.
8. Comparar estratégias de 33 combinações (aleatória, guiada por frequências históricas e diversificada), lembrando que todas têm a mesma chance da Sena se contiverem 33 combinações distintas.

## 13. Conclusões preliminares

- **Sim, há diferenças históricas observáveis:** no conjunto consultado, a dezena 10 apareceu 365 vezes e a 26, 250 vezes.
- **A diferença é relevante como objeto de análise:** o desvio da dezena 26 merece atenção em uma checagem binomial com correção para múltiplas comparações; isso deve ser reproduzido com dados brutos e confirmado por simulação global.
- **Não há base para prever o próximo sorteio:** frequências passadas não modificam a probabilidade teórica futura de cada dezena sob um sorteio justo.
- **Para o bolão, o ganho objetivo vem de comprar mais combinações distintas e evitar duplicatas entre apostas**, não de escolher números considerados quentes ou atrasados.
- **O dado mais importante para a decisão de apostas é o número de combinações distintas compradas.** Com R$ 198 em apostas simples, 33 jogos diferentes dão uma chance de Sena de aproximadamente 1 em 1.517.087.

---

## Referências e links consultados

1. [CAIXA — Mega-Sena: regras, preços, probabilidades e Bolão](https://loterias.caixa.gov.br/Paginas/mega-sena.aspx)
2. [CAIXA — Comunicados Importantes, Mega da Virada 2026](https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx)
3. [CAIXA Notícias — Prêmio da Mega da Virada 2026 deve ultrapassar R$ 1 bilhão (03/11/2026)](https://caixanoticias.caixa.gov.br/Paginas/Not%C3%ADcias/2026/11-NOVEMBRO/Premio-da-Mega-da-Virada-2026-deve-ultrapassar-R-1-bilhao.aspx)
4. [CAIXA — Cronograma oficial de dezembro de 2026 (PDF)](https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_12_dezembro_2026.pdf)
5. [Arquivo Mega — histórico dos 3.099 concursos em PDF](https://arquivomega.com.br/megasena/download/megasena-todos-os-resultados.pdf)
6. [Arquivo Mega — página de concursos e arquivos para download](https://arquivomega.com.br/megasena/concursos)
7. [LotoGestão — dados abertos e conjuntos versionados](https://lotogestao.com.br/dados-abertos/)
8. [IA da Loteria — frequência de todas as 60 dezenas, atualizada após o concurso 3099](https://www.iadaloteria.com.br/estatisticas/mega-sena/numeros-mais-sorteados)
9. [Portal de Loterias — estatísticas gerais da Mega-Sena](https://www.portaldeloterias.com.br/megasena/estatisticas)
10. [LotoLoterias — estatísticas históricas e atrasos](https://lotoloterias.com/mega-sena/estatisticas/)
11. [Bicho — estatísticas da Mega-Sena; série declarada do concurso 66 ao 3099](https://bicho.app.br/mega-sena/estatisticas/)
12. [CAIXA — transmissão oficial do concurso 3099, 15/12/2026](https://www.youtube.com/watch?v=nyKLwEVK67I)

**Data de acesso às páginas:** 29/12/2026.
