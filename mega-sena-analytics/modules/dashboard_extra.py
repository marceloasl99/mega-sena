"""
Páginas extras do dashboard (Streamlit): prêmios/valor esperado, popularidade e
rateio, rodas matemáticas com garantia e bateria de aleatoriedade.

Separadas em módulo próprio para manter `dashboard.py` legível.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules import aleatoriedade as aleat
from modules import premiacao as prem
from modules import popularidade as pop
from modules.base_enriquecida import carregar_base_completa
from modules.probabilidades import PRECO_APOSTA_SIMPLES_PADRAO
from modules.roda import (
    construir_roda,
    explicar_roda,
    probabilidade_por_monte_carlo,
    tabela_rodas,
)


def _brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data(show_spinner=False)
def _base() -> pd.DataFrame:
    return carregar_base_completa()


@st.cache_data(show_spinner=False)
def _modelo() -> Dict[str, Any]:
    return pop.carregar_modelo()


# ---------------------------------------------------------------------------
# Página 10 — Prêmios e Valor Esperado
# ---------------------------------------------------------------------------
def pagina_premios() -> None:
    st.title("💰 Prêmios e Valor Esperado")
    st.caption(
        "A pergunta que decide tudo: **quanto volta por real apostado?** "
        "Aqui o valor esperado é calculado com as regras oficiais e conferido contra "
        "os prêmios realmente pagos nos 3.099 concursos."
    )

    df = _base()
    ret = prem.retorno_empirico_global(df)
    c1, c2, c3 = st.columns(3)
    c1.metric("Retorno empírico (pago / arrecadado)", f"{ret['retorno_sobre_arrecadacao']*100:.1f}%")
    c1.caption(f"Perda esperada por R$ 1 apostado: {_brl(ret['perda_por_real_apostado'])}")
    c2.metric("Prêmio bruto previsto na regra", f"{ret['retorno_teorico_regra_atual']*100:.2f}%")
    c2.caption("Manual de Produtos Loterias CAIXA v18 (Circular 1.093/2025)")
    c3.metric("Prêmio líquido após IR (13,8%)", f"{ret['retorno_liquido_oficial_apos_ir']*100:.2f}%")
    c3.caption(f"Base medida: {ret['concursos_medidos']} concursos ({ret['anos']})")

    st.subheader("Distribuição oficial da arrecadação")
    st.dataframe(prem.tabela_regras(), width="stretch")
    st.caption(
        "Redistribuição: 40% sena · 13% quina · 15% quadra · 22% acumulado para "
        "concursos de final 0 e 5 · 10% reserva da Mega da Virada."
    )

    with st.expander("📈 Retorno efetivamente pago, ano a ano"):
        g = prem.retorno_empirico_por_ano(df)
        fig = px.line(g, x="ano", y="retorno_sobre_arrecadacao", markers=True,
                      title="Fração da arrecadação devolvida em prêmios")
        fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(fig, width="stretch")
        st.dataframe(g, width="stretch")

    st.divider()
    st.subheader("🧮 Calculadora de valor esperado")
    tip = prem.premios_tipicos_recentes(df)
    col1, col2, col3 = st.columns(3)
    premio_sena = col1.number_input(
        "Prêmio estimado da sena (1ª faixa, com acumulado)",
        min_value=1_000_000.0, value=float(max(1e7, tip["premio_sena_mediano"] or 1e7)),
        step=1_000_000.0, format="%.2f",
    )
    arrecadacao = col2.number_input(
        "Arrecadação esperada do concurso",
        min_value=1_000_000.0, value=float(tip["arrecadacao_mediana"] or 5e7), step=1_000_000.0,
    )
    multiplicador = col3.slider(
        "Multiplicador de rateio (1,0 = aposta média; >1 = combinação impopular)",
        0.7, 1.6, 1.0, 0.05,
    )

    preco = PRECO_APOSTA_SIMPLES_PADRAO
    bilhetes = arrecadacao / preco
    pools = prem.pools_por_regra(arrecadacao)
    ev = prem.valor_esperado_aposta(
        pool_sena=premio_sena,
        pool_quina=pools["pool_quina"],
        pool_quadra=pools["pool_quadra"],
        bilhetes_em_circulacao=bilhetes,
        multiplicador_rateio=multiplicador,
        preco_aposta=preco,
    )

    a, b, c, d = st.columns(4)
    a.metric("Valor esperado da aposta", _brl(ev["ev_total"]))
    a.caption(f"Custo: {_brl(ev['custo'])}")
    b.metric("Retorno esperado", f"{ev['retorno_pct']:.1f}%")
    c.metric("Perda esperada", _brl(ev["perda_esperada"]))
    d.metric("Apostas em circulação", f"{bilhetes:,.0f}".replace(",", "."))
    d.caption(f"Chance de acertar a sena sozinho: 1 em {bilhetes*50063860/6:,.0f}".replace(",", "."))

    st.plotly_chart(
        px.bar(
            x=["Sena", "Quina", "Quadra"], y=[ev["ev_sena"], ev["ev_quina"], ev["ev_quadra"]],
            labels={"x": "Faixa", "y": "Valor esperado (R$)"},
            title="De onde vem o valor esperado",
        ),
        width="stretch",
    )
    st.info(
        "**Nenhum multiplicador, estratégia ou roda torna esta aposta positiva.** "
        "O máximo que uma combinação impopular faz é reduzir o rateio: multiplicar o "
        "valor esperado em ~1,2x–1,5x, o que ainda deixa o retorno bem abaixo de 100%."
    )

    st.divider()
    st.subheader("⏳ Quanto tempo (e quanto dinheiro) até acertar?")
    st.dataframe(prem.tabela_paciencia(), width="stretch")
    st.caption(
        "Tempo mediano para acertar a sena jogando 3 vezes por semana: "
        f"{prem.tempo_ate_primeiro_acerto(1/50063860, 3.0, 0.5)['anos']:,.0f} anos."
    )

    st.divider()
    st.subheader("🎄 Mega da Virada")
    hist_v = prem.historico_mega_da_virada(df)
    st.dataframe(hist_v.tail(10), width="stretch")
    col1, col2, col3 = st.columns(3)
    premio_v = col1.number_input("Prêmio principal estimado", value=1_000_000_000.0, step=50_000_000.0,
                                 format="%.2f", key="virada_premio")
    bilhetes_v = col2.number_input("Apostas esperadas no concurso", value=500_000_000.0,
                                   step=50_000_000.0, format="%.0f", key="virada_bilhetes")
    mult_v = col3.slider("Multiplicador de rateio", 0.7, 1.6, 1.0, 0.05, key="virada_mult")
    sim = prem.simular_mega_da_virada(
        premio_principal=premio_v,
        bilhetes_estimados=bilhetes_v,
        multiplicador_rateio=mult_v,
    )
    a, b, c = st.columns(3)
    a.metric("Co-acertadores esperados da sena", f"{sim['co_acertadores_esperados_sena']:.1f}")
    b.metric("Probabilidade de ganhar sozinho", f"{sim['p_ganhar_sozinho']*100:.3f}%")
    c.metric("Valor esperado da aposta", _brl(sim["ev_aposta_simples"]))
    st.caption(
        f"Retorno esperado: {sim['retorno_pct']:.1f}% do valor apostado — "
        f"perda esperada de {_brl(sim['perda_esperada_por_aposta'])} por aposta de "
        f"{_brl(PRECO_APOSTA_SIMPLES_PADRAO)}."
    )


# ---------------------------------------------------------------------------
# Página 11 — Popularidade e Rateio
# ---------------------------------------------------------------------------
def pagina_popularidade() -> None:
    st.title("🧠 Popularidade e Rateio")
    st.markdown(
        """
        Todos os 50.063.860 sêxtuplos têm **exatamente a mesma chance** de sair.
        Mas o prêmio é **dividido entre os acertadores** — e as pessoas não escolhem
        dezenas ao acaso. O único efeito real, mensurável e utilizável em loteria é este:
        **escolher uma combinação impopular aumenta a sua parte do prêmio.**

        Este módulo estima esse efeito com dados brasileiros: o número de ganhadores
        de quadra publicado pela CAIXA em cada concurso é comparado com o esperado
        dado o volume de apostas, e regredido sobre as características da combinação
        sorteada. Referências: Chernoff (1981), Stern & Cover (1989, JASA),
        Haigh (1997, JRSS-A), Simon (1998), Cox et al. (1998),
        Baker & McHale (2009), Polin et al. (2021).
        """
    )

    modelo = _modelo()
    coefs = pd.DataFrame(modelo["coeficientes"])
    st.subheader("Modelo estimado")
    c1, c2, c3 = st.columns(3)
    c1.metric("Concursos usados", f"{modelo['n_concursos']:,}".replace(",", "."))
    c1.caption(modelo["periodo"])
    c2.metric("R² do modelo", f"{modelo['r2']:.3f}")
    c3.metric(
        "Validação fora da amostra",
        f"r = {modelo['validacao_fora_da_amostra']['correlacao_previsto_observado']:.2f}",
    )
    c3.caption(f"treino até {modelo['validacao_fora_da_amostra']['ano_corte']} → teste em diante")

    st.dataframe(
        coefs[["variavel", "coeficiente", "t", "p_valor", "multiplicador_por_unidade", "descricao"]],
        width="stretch",
    )
    st.caption(
        "Leitura: cada dezena entre 1 e 31 multiplica o número esperado de acertadores de "
        "quadra por ~1,11 (efeito aniversário). Cada dezena entre 1 e 12 acrescenta outros "
        "~1,12 (meses do ano). Dezenas redondas (10, 20, …, 60) reduzem a popularidade."
    )
    for caveat in modelo["caveats"]:
        st.warning(caveat, icon="⚠️")

    st.divider()
    st.subheader("📊 Evidência direta (sem modelo)")
    st.caption(
        "Taxa de rateio observada conforme o número de dezenas ≤ 31 na combinação sorteada. "
        "É o mesmo efeito, medido sem nenhuma regressão."
    )
    tab = pop.comparar_com_historico()
    fig = px.bar(
        tab, x="n_le31", y="taxa_rateio_mediana",
        labels={"n_le31": "Dezenas ≤ 31 na combinação sorteada",
                "taxa_rateio_mediana": "Ganhadores de quadra / esperado"},
        title="Popularidade medida nos dados oficiais",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(tab, width="stretch")

    st.divider()
    st.subheader("🎯 Teste o seu jogo")
    col1, col2 = st.columns([2, 1])
    with col1:
        dezenas_txt = st.text_input(
            "Seis dezenas (ex.: 02 17 29 34 51 58)", value="37 41 45 49 53 59"
        )
    with col2:
        modo = st.selectbox("Modo de busca", ["conservador", "completo"])

    try:
        nums = sorted(int(x) for x in dezenas_txt.replace(",", " ").split())
        if len(nums) != 6 or len(set(nums)) != 6 or min(nums) < 1 or max(nums) > 60:
            raise ValueError
        r = pop.indice_popularidade(nums, modelo)
        a, b, c = st.columns(3)
        a.metric("Índice de popularidade", f"{r.indice_popularidade:.3f}", r.rotulo)
        b.metric("Multiplicador do valor esperado", f"× {r.multiplicador_valor_esperado:.3f}")
        c.metric("Ganhadores esperados vs. média", f"× {r.ganhadores_quadra_relativos:.3f}")
        st.plotly_chart(
            px.bar(
                x=list(r.componentes.keys()), y=list(r.componentes.values()),
                labels={"x": "característica", "y": "multiplicador"},
                title="Decomposição do índice",
            ),
            width="stretch",
        )
    except ValueError:
        st.error("Informe exatamente 6 dezenas distintas entre 1 e 60.")

    st.divider()
    st.subheader("🔎 Gerador de combinações impopulares")
    st.caption(
        "Busca local que minimiza o índice de popularidade. **Não aumenta a chance de "
        "acerto** — apenas reduz o rateio esperado."
    )
    if st.button("Gerar 5 combinações impopulares"):
        rng_lista = pop.melhor_combinacao_impopular(modelo=modelo, modo=modo, n_retornos=5)
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "combinação": " - ".join(f"{d:02d}" for d in r.dezenas),
                        "índice": r.indice_popularidade,
                        "multiplicador_ev": r.multiplicador_valor_esperado,
                        "classificação": r.rotulo,
                    }
                    for r in rng_lista
                ]
            ),
            width="stretch",
        )
        if modo == "completo":
            st.caption(
                "No modo 'completo' o otimizador explora também dezenas redondas e pares "
                "consecutivos, extrapolando para regiões pouco observadas. Use o modo "
                "'conservador' para ficar dentro do efeito mais bem identificado."
            )


# ---------------------------------------------------------------------------
# Página 12 — Rodas com garantia
# ---------------------------------------------------------------------------
def pagina_rodas() -> None:
    st.title("🛞 Rodas Matemáticas (garantia verificada)")
    st.caption(
        "Uma roda é um conjunto de apostas construído de forma combinatória para "
        "**garantir** um prêmio mínimo se o sorteio cair dentro do seu grupo de dezenas."
    )
    for linha in explicar_roda():
        st.markdown(f"- {linha}")

    col1, col2, col3 = st.columns(3)
    v = col1.slider("Dezenas no seu grupo (pool)", 7, 16, 12)
    t = col2.selectbox("Acertos garantidos", [4, 5], index=0)
    m = col3.selectbox("Se quantas das 6 sorteadas estiverem no pool", [4, 5, 6], index=2)

    if t > m:
        st.error("O número de acertos garantidos não pode ser maior que o gatilho.")
        return

    with st.spinner("Construindo e verificando a garantia por enumeração exaustiva..."):
        pool = list(range(1, v + 1))
        roda = construir_roda(pool, t=t, m=m)

    a, b, c, d = st.columns(4)
    a.metric("Jogos necessários", roda.n_blocos)
    b.metric("Custo", _brl(roda.custo_total))
    c.metric("Garantia verificada", "✅ SIM" if roda.garantia_verificada else "❌ NÃO")
    c.caption(f"{roda.cenarios_testados:,} cenários testados".replace(",", "."))
    d.metric("P(atingir o pool)", f"{roda.p_pool_atingido*100:.5f}%")
    d.caption("probabilidade de a garantia ser acionada")

    st.dataframe(pd.DataFrame(roda.blocos, columns=[f"d{i}" for i in range(1, 7)]),
                 width="stretch")
    st.download_button(
        "📥 Baixar jogos em CSV",
        data=",".join(f"d{i}" for i in range(1, 7)) + "\n"
        + "\n".join(",".join(str(x) for x in b) for b in roda.blocos),
        file_name=f"roda_v{v}_t{t}_m{m}.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Comparação: roda x apostas avulsas")
    st.caption(
        "A probabilidade incondicional de prêmio é quase idêntica à de comprar o mesmo "
        "número de apostas avulsas: o ganho da roda é a garantia condicional e a menor "
        "variância, não uma chance maior."
    )
    with st.spinner("Medindo por Monte Carlo..."):
        mc = probabilidade_por_monte_carlo(roda.blocos, n_simulacoes=300_000)
    teo = roda.n_blocos * 21465 / 50063860
    col1, col2 = st.columns(2)
    col1.metric("P(quadra ou mais) — roda", f"{mc['p_quadra_ou_mais']*100:.4f}%")
    col2.metric("P(quadra ou mais) — apostas avulsas (esperado)", f"{teo*100:.4f}%")

    st.divider()
    st.subheader("Tabela de rodas (4 se 6)")
    if st.button("Calcular tabela completa (9 a 15 dezenas)"):
        with st.spinner("Calculando..."):
            st.dataframe(tabela_rodas((9, 10, 11, 12, 13, 14, 15)).to_string(index=False)
                         and tabela_rodas((9, 10, 11, 12, 13, 14, 15)), width="stretch")


# ---------------------------------------------------------------------------
# Página 13 — Testes de aleatoriedade
# ---------------------------------------------------------------------------
def pagina_aleatoriedade() -> None:
    st.title("🎲 Testes de Aleatoriedade e Estratégias")
    st.caption(
        "Todos os testes estatísticos que a literatura aplica em loterias, rodados sobre "
        "os 3.099 concursos da Mega-Sena — com p-valores calibrados por Monte Carlo."
    )
    n_sim = st.slider("Simulações de calibração", 20, 200, 60, 20, key="calib")
    with st.spinner("Rodando a bateria completa..."):
        rel = aleat.bateria_completa(n_sim_calibracao=n_sim)

    st.success(rel["veredito"]) if not rel["testes_rejeitados_5pct"] else st.info(rel["veredito"])

    st.subheader("1. Uniformidade global (qui-quadrado corrigido)")
    q = rel["uniformidade_global"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Q corrigido", f"{q['q_corrigido']:.2f} (gl=59)")
    c2.metric("p-valor", f"{q['p_valor_corrigido']:.4f}")
    c3.metric("Amplitude", f"{q['amplitude_observada']} aparições")
    st.caption(
        f"Fator de correção exato para amostragem sem reposição: "
        f"{q['fator_correcao_sem_reposicao']:.4f}"
    )

    st.subheader("2. Uniformidade por posição de sorteio")
    st.dataframe(pd.DataFrame(rel["posicoes"]), width="stretch")

    st.subheader("3. Tempo de espera entre aparições")
    e = rel["espera_geometrica"]
    st.json({k: v for k, v in e.items() if k != "interpretacao"})
    st.caption(
        "p-valor nominal do qui-quadrado **não é válido** aqui (os intervalos das 60 dezenas "
        "são dependentes): é preciso comparar com a distribuição nula simulada, cuja "
        f"estatística média é {e.get('nulo_media_chi2')}. p-valor calibrado: "
        f"{e.get('p_valor_empirico'):.3f}."
    )

    st.subheader("4. Distribuição da soma das dezenas")
    st.json(rel["soma"])

    st.subheader("5. Estratégias 'populares' testadas fora da amostra")
    st.dataframe(pd.DataFrame(rel["estrategias"]), width="stretch")
    st.caption(
        "Teste walk-forward: em cada concurso, joga-se o que a estratégia indicaria com base "
        "nos 200 concursos anteriores. Média teórica de acertos ao acaso: 0,60 por sorteio. "
        "p-valores com correção de Bonferroni para 3 comparações."
    )

    st.subheader("6. Sobredispersão do número de ganhadores")
    st.json(rel["sobredispersao"])
    st.caption(
        "Este é o contraste decisivo: os SORTEIOS são compatíveis com aleatoriedade, mas os "
        "APOSTADORES não escolhem ao acaso. É exatamente essa assimetria que o módulo de "
        "popularidade explora."
    )
