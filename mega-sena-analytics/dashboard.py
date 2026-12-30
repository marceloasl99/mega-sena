"""
Mega-Sena Analytics & Bolão Optimizer — Dashboard Interativo (Streamlit + Plotly)

Execute localmente com:
    streamlit run dashboard.py

Configuração padrão carregada automaticamente na abertura:
- Orçamento total: R$ 200,00
- Participantes: 4
- Contribuição individual: R$ 50,00 (25% cada, divisão igualitária)
- Comparação de apostas de 6 a 20 dezenas
- Estratégias aleatória, histórica, recente, mista, diversificada e otimizada
- Recomendação imediata "Qual a melhor composição para o meu bolão?"
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from modules.analise_estatistica import (
    analisar_padroes_estruturais,
    analisar_pares_e_trincas,
    analise_temporal_janelas,
    calcular_atrasos_e_intervalos,
    calcular_tabela_frequencias,
    extrair_contagens_de_historico,
    simulacao_monte_carlo_uniformidade,
    teste_qui_quadrado_sem_reposicao,
)
from modules.bolao import (
    MODALIDADES_ORGANIZACAO,
    REGRAS_BOLAO_CAIXA,
    calcular_orcamento_disponivel,
    gerar_relatorio_estatistico_pdf,
    montar_tabela_participantes,
    planejar_recibos_bolao_caixa,
)
from modules.coleta_dados import (
    atualizar_historico_caixa,
    carregar_dados_projeto,
    localizar_raiz_projeto,
)
from modules.combinatoria import formatar_aposta, matriz_sobreposicao, metricas_cobertura_carteira
from modules.dashboard_extra import (
    pagina_aleatoriedade,
    pagina_popularidade,
    pagina_premios,
    pagina_rodas,
)
from modules.gerador_apostas import ESTRATEGIAS_DESCRICAO, gerar_carteira
from modules.otimizador import comparar_cenarios_e_recomendar, comparar_todas_estrategias
from modules.probabilidades import (
    PRECO_APOSTA_SIMPLES_PADRAO,
    TOTAL_COMBINACOES_SENA,
    combinacoes_simples,
    preco_aposta,
    probabilidades_modalidade,
    tabela_modalidades,
)
from modules.simulador import simular_carteira, simular_varias_carteiras

st.set_page_config(
    page_title="Mega-Sena Analytics & Bolão Optimizer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <div style="text-align:center; padding: 10px 0 4px 0;">
        <h1 style="margin:0; font-size:2.1rem;">🎯 Mega-Sena Analytics &amp; Bolão Optimizer</h1>
        <p style="margin:4px 0 0 0; color:#666;">
            Análise estatística rigorosa · Planejamento financeiro · Otimização combinatória de apostas
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)


def _fmt_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_int(valor: int) -> str:
    return f"{int(valor):,}".replace(",", ".")


def _init_state() -> None:
    defaults = {
        "orcamento_total": 200.0,
        "participantes": 4,
        "reserva_despesas": 0.0,
        "tarifa_servico_pct": 0.0,
        "preco_simples": PRECO_APOSTA_SIMPLES_PADRAO,
        "min_dezenas": 6,
        "max_dezenas": 20,
        "divisao_tipo": "Igualitária",
        "seed_global": 42,
        "df_participantes": pd.DataFrame(
            [
                {"nome": "Participante 1", "contribuicao": 50.0, "cotas": 1},
                {"nome": "Participante 2", "contribuicao": 50.0, "cotas": 1},
                {"nome": "Participante 3", "contribuicao": 50.0, "cotas": 1},
                {"nome": "Participante 4", "contribuicao": 50.0, "cotas": 1},
            ]
        ),
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_state()


@st.cache_data(show_spinner=False, ttl=300)
def _carregar_base():
    return carregar_dados_projeto()


@st.cache_data(show_spinner=False)
def _rodar_analise_base(contagens_items, n_concursos: int, n_sim_mc: int = 3000):
    contagens = dict(contagens_items)
    df_freq = calcular_tabela_frequencias(contagens, n_concursos)
    teste_q = teste_qui_quadrado_sem_reposicao(contagens, n_concursos)
    mc_unif = simulacao_monte_carlo_uniformidade(
        contagens, n_concursos, n_simulacoes=n_sim_mc, seed=42
    )
    return df_freq, teste_q, mc_unif


def _render_recomendacao_automatica(
    orcamento: float,
    participantes: int,
    min_dezenas: int,
    max_dezenas: int,
) -> None:
    """Renderiza a seção 'Qual a melhor composição para o meu bolão?'."""
    with st.spinner("Calculando cenários e carteiras reais..."):
        dados = _carregar_base()
        if dados["modo"] == "completa_concurso_a_concurso":
            cont, n_conc = extrair_contagens_de_historico(dados["df_historico"])
            df_freq_rec = None
        else:
            dfp = dados["df_frequencias_pesquisa"]
            cont = dict(zip(dfp["dezena"].astype(int), dfp["aparicoes"].astype(int)))
            n_conc = int(dados["pesquisa_previa"]["total_concursos"])
            df_freq_rec = None
        df_freq_full = calcular_tabela_frequencias(cont, n_conc)

        rec = comparar_cenarios_e_recomendar(
            orcamento=orcamento,
            participantes=participantes,
            df_freq_completa=df_freq_full,
            df_freq_recente=df_freq_rec,
            preco_simples=st.session_state["preco_simples"],
            min_dezenas=min_dezenas,
            max_dezenas=max_dezenas,
            seed=st.session_state["seed_global"],
        )

    st.subheader("🏆 Qual a melhor composição para o meu bolão?")
    exp = rec["explicacao"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Cenário recomendado", f"{exp['codigo_recomendado'] or '—'} — {exp['recomendacao_principal'][:38]}")
    m2.metric("Custo estimado", _fmt_brl(exp["custo_recomendado"]))
    m3.metric("Por pessoa", _fmt_brl(exp["custo_por_pessoa_recomendado"]))

    st.dataframe(rec["tabela"], width="stretch", hide_index=True)

    if exp.get("mesma_probabilidade_sena"):
        st.info(
            f"**Empate matemático declarado:** os cenários {', '.join(exp['empatados_sena'])} compram "
            f"exatamente {exp['max_combinacoes_unicas']} combinações simples distintas — "
            f"a probabilidade de Sena é IDÊNTICA ({exp['chance_sena_max']}). A escolha entre eles "
            "depende apenas de preferência operacional (facilidade de registro em recibos, "
            "multiplicidade de prêmios menores e cobertura descritiva de dezenas/pares)."
        )

    st.markdown("**Parecer técnico:**")
    for ponto in exp["pontos_chave"]:
        st.markdown(f"- {ponto}")

    cod = exp.get("codigo_recomendado")
    if cod and cod in rec["carteiras"]:
        cart = rec["carteiras"][cod]
        met = metricas_cobertura_carteira(cart, preco_simples=st.session_state["preco_simples"])
        with st.expander(f"🔍 Detalhes da carteira recomendada (Cenário {cod})"):
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Jogos", met["qtd_jogos"])
            k1.metric("Custo", _fmt_brl(met["custo_total"]))
            k2.metric("Comb. únicas", _fmt_int(met["combinacoes_unicas"]))
            k2.metric("Dezenas cobertas", f"{met['dezenas_cobertas']}/60")
            k3.metric("Pares únicos", _fmt_int(met["pares_unicos"]))
            k3.metric("Trincas únicas", _fmt_int(met["trincas_unicas"]))
            k4.metric("Sobreposição máx.", met["sobreposicao_maxima"])
            k4.metric("Chance de Sena", f"1 em {_fmt_int(round(met['chance_sena_1_em']))}")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Jogo": i + 1,
                            "Dezenas": formatar_aposta(ap),
                            "Nº dezenas": len(ap),
                            "Comb. internas": combinacoes_simples(len(ap)),
                            "Custo": preco_aposta(len(ap), st.session_state["preco_simples"]),
                        }
                        for i, ap in enumerate(cart)
                    ]
                ),
                width="stretch",
                hide_index=True,
            )


# ==================== SIDEBAR — CONFIGURAÇÃO GLOBAL ====================
with st.sidebar:
    st.header("⚙️ Configuração do Bolão")
    st.session_state["orcamento_total"] = st.number_input(
        "Orçamento total (R$)", 6.0, 500_000.0,
        float(st.session_state["orcamento_total"]), 10.0,
    )
    st.session_state["participantes"] = st.number_input(
        "Participantes", 1, 100, int(st.session_state["participantes"]), 1,
    )
    st.session_state["reserva_despesas"] = st.number_input(
        "Reserva p/ despesas (R$)", 0.0, 100_000.0,
        float(st.session_state["reserva_despesas"]), 5.0,
    )
    st.session_state["tarifa_servico_pct"] = st.slider(
        "Tarifa de serviço (%)", 0.0, 35.0,
        float(st.session_state["tarifa_servico_pct"]), 1.0,
        help="0% para bolão montado pelo próprio grupo na lotérica; até 35% em bolões prontos/canal online.",
    )
    st.session_state["seed_global"] = st.number_input(
        "Semente aleatória", 1, 999_999, int(st.session_state["seed_global"]), 1,
    )

    st.markdown("---")
    st.markdown("**ℹ️ Sobre o projeto**")
    st.caption(
        "Ferramenta de análise e planejamento — **não afiliada à CAIXA**. "
        "Frequências históricas não alteram a probabilidade do próximo sorteio. "
        "Aposte com responsabilidade."
    )

pagina = st.sidebar.radio(
    "Navegação",
    [
        "1. Visão Geral",
        "2. Análise Estatística",
        "3. Planejador Financeiro",
        "4. Comparador de Modalidades",
        "5. Gerador de Apostas",
        "6. Comparador de Estratégias",
        "7. Simulador Monte Carlo",
        "8. Gestão do Bolão",
        "9. Histórico e Auditoria",
        "10. Prêmios e Valor Esperado",
        "11. Popularidade e Rateio",
        "12. Rodas com Garantia",
        "13. Testes de Aleatoriedade",
    ],
)

# Carrega base de dados (cacheado)
dados = _carregar_base()
modo_base = dados["modo"]
pesquisa = dados["pesquisa_previa"]
metadata = dados["metadata"]
df_hist = dados["df_historico"]

# Frequências de referência
if modo_base == "completa_concurso_a_concurso":
    contagens, n_concursos = extrair_contagens_de_historico(df_hist)
else:
    dfp = dados["df_frequencias_pesquisa"]
    contagens = dict(zip(dfp["dezena"].astype(int), dfp["aparicoes"].astype(int)))
    n_concursos = int(pesquisa["total_concursos"])

df_freq, teste_q, mc_unif = _rodar_analise_base(
    sorted(contagens.items()), n_concursos, n_sim_mc=3000
)
orc_disponivel = calcular_orcamento_disponivel(
    st.session_state["orcamento_total"],
    st.session_state["reserva_despesas"],
    st.session_state["tarifa_servico_pct"],
    st.session_state["preco_simples"],
)["disponivel_valor_facial_apostas"]

# ==================== PÁGINA 1 — VISÃO GERAL ====================
if pagina == "1. Visão Geral":
    st.title("📊 Visão Geral")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Concursos analisados", _fmt_int(n_concursos))
    c1.metric("Modo da base", "Completa" if modo_base == "completa_concurso_a_concurso" else "Pesquisa prévia")
    c2.metric("Mais frequente", f"{int(df_freq.iloc[0]['dezena']):02d} ({int(df_freq.iloc[0]['aparicoes'])})")
    c2.metric("Menos frequente", f"{int(df_freq.iloc[-1]['dezena']):02d} ({int(df_freq.iloc[-1]['aparicoes'])})")
    c3.metric("Teste Q corrigido", f"{teste_q['q_corrigido']:.2f} (gl=59)")
    c3.metric("p-valor global", f"{teste_q['p_valor_corrigido']:.4f}")
    c4.metric("Orçamento p/ apostas", _fmt_brl(orc_disponivel))
    c4.metric("Aposta simples", _fmt_brl(st.session_state["preco_simples"]))

    st.markdown("---")
    st.subheader("🎰 Mega da Virada 2026 — Concurso 3100")
    esp = pesquisa["proximo_concurso_especial"]
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Concurso", str(esp["concurso"]))
    e2.metric("Sorteio", esp["data_sorteio"])
    e3.metric("Encerramento apostas", esp["encerramento_apostas"])
    e4.metric("Prêmio estimado", _fmt_brl(esp["estimativa_premio"]))
    st.caption(
        "Mega da Virada 2026 (concurso 3100): sorteio em 01/01/2027 às 11h. "
        "Apostas individuais até 31/12 às 22h; cotas de bolões digitais até 01/01 às 9h. "
        "Compre pelo app Loterias CAIXA ou loteriasonline.caixa.gov.br."
    )

    st.markdown("---")
    st.subheader("Probabilidades oficiais por aposta simples (6 dezenas)")
    p1, p2, p3 = st.columns(3)
    p1.metric("Sena", f"1 em {_fmt_int(round(TOTAL_COMBINACOES_SENA))}")
    p2.metric("Quina", "1 em 7.985.456")
    p3.metric("Quadra", "1 em 464.158")

    st.markdown("---")
    st.subheader("Top 10 dezenas mais frequentes (histórico)")
    st.dataframe(df_freq.head(10), width="stretch", hide_index=True)
    st.caption(
        "Frequência histórica é descritiva: em sorteios justos cada dezena tem 10% de chance "
        "em cada concurso, independentemente do passado."
    )

    _render_recomendacao_automatica(
        orc_disponivel,
        int(st.session_state["participantes"]),
        6,
        20,
    )


# ==================== PÁGINA 2 — ANÁLISE ESTATÍSTICA ====================
elif pagina == "2. Análise Estatística":
    st.title("📈 Análise Estatística do Histórico")

    st.markdown("**Janelas temporais disponíveis** (requer base completa concurso a concurso):")
    if modo_base == "completa_concurso_a_concurso":
        janelas = analise_temporal_janelas(df_hist)
        janela_sel = st.selectbox("Selecionar janela:", list(janelas.keys()))
        df_vis = janelas[janela_sel]
        st.caption(f"Janela: **{janela_sel}** — {len(df_vis) and 'base completa' or ''}")
    else:
        df_vis = df_freq
        st.warning(
            "Base em modo **pesquisa prévia agregada** (apenas totais dos 3.099 concursos). "
            "Para janelas temporais, atrasos calculados e pares/trincas, atualize o histórico "
            "com internet: `python -m modules.coleta_dados --atualizar`."
        )

    c1, c2 = st.columns(2)
    with c1:
        # Heatmap no formato do volante
        mat = np.zeros((6, 10))
        for _, r in df_vis.iterrows():
            d = int(r["dezena"])
            mat[(d - 1) // 10, (d - 1) % 10] = r["aparicoes"]
        fig_hm = px.imshow(
            mat,
            text_auto=True,
            color_continuous_scale="YlGn",
            labels=dict(x="", y="", color="Aparições"),
            aspect="auto",
        )
        fig_hm.update_layout(
            title=f"Matriz de Calor no Formato do Volante — {len(df_vis)} concursos",
            yaxis=dict(autorange="reversed", showticklabels=False),
            xaxis=dict(showticklabels=False),
            height=380,
        )
        st.plotly_chart(fig_hm, width="stretch")

    with c2:
        df_z = df_vis.sort_values("z_score")
        fig_z = px.bar(
            df_z,
            x="z_score",
            y=df_z["dezena"].map(lambda x: f"{x:02d}"),
            orientation="h",
            color="z_score",
            color_continuous_scale="RdBu",
            color_continuous_midpoint=0,
            title="Z-score Marginal por Dezena",
            labels={"y": "Dezena", "z_score": "Z-score"},
            height=380,
        )
        fig_z.add_vline(x=-2, line_dash="dash", line_color="orange")
        fig_z.add_vline(x=2, line_dash="dash", line_color="orange")
        st.plotly_chart(fig_z, width="stretch")

    st.subheader("Ranking Completo e Testes Individuais (Binomial, Bonferroni e Benjamini-Hochberg)")
    st.dataframe(df_vis, width="stretch", hide_index=True)

    st.markdown("---")
    ca, cb = st.columns(2)
    with ca:
        st.subheader("⏳ Dezenas Mais Atrasadas")
        if modo_base == "completa_concurso_a_concurso":
            df_atr = calcular_atrasos_e_intervalos(df_hist)
            st.dataframe(df_atr.head(15), width="stretch", hide_index=True)
        else:
            st.dataframe(dados["df_atrasos_pesquisa"], width="stretch", hide_index=True)
            st.caption("Atrasos após o concurso 3099 conforme pesquisa prévia. Atraso não aumenta a chance (10%) no próximo concurso.")
    with cb:
        st.subheader("🔄 Pares e Trincas Mais Frequentes")
        if modo_base == "completa_concurso_a_concurso":
            pares_trincas = analisar_pares_e_trincas(df_hist, top_n=10)
            st.markdown("**Top 10 Pares (Bonferroni p/ 1.770 pares):**")
            st.dataframe(pares_trincas["pares"], width="stretch", hide_index=True)
            st.markdown("**Top 10 Trincas (Bonferroni p/ 34.220 trincas):**")
            st.dataframe(pares_trincas["trincas"], width="stretch", hide_index=True)
        else:
            cortes = pesquisa["cortes_recentes_documentados"]
            st.markdown(
                f"""
                - **Histórico completo (1–3099):** líder **10** (365) | menor **26** (250)
                - **Últimos 100 concursos ({cortes['ultimos_100']['intervalo']}):** líder **30** (17) | menor **26** (3)
                - **Últimos 12 meses ({cortes['ultimos_12_meses']['intervalo']}):** líder **06** (23) | menores **34** (6), **26** (7)
                """
            )

    if modo_base == "completa_concurso_a_concurso":
        st.markdown("---")
        st.subheader("Análises Estruturais (Pares/Ímpares, Faixas, Soma e Consecutivos)")
        padroes = analisar_padroes_estruturais(df_hist)
        e1, e2 = st.columns(2)
        with e1:
            st.dataframe(padroes["pares_impares"], width="stretch", hide_index=True)
        with e2:
            st.dataframe(padroes["faixas"], width="stretch", hide_index=True)
        st.write(
            f"**Soma média observada:** {padroes['soma']['media_observada']} (teórica: {padroes['soma']['media_teorica']}) | "
            f"**Repetições médias entre concursos consecutivos:** {padroes['repeticao_consecutivos']['media_observada']} "
            f"(teórica: {padroes['repeticao_consecutivos']['media_teorica']}) | "
            f"**Sorteios com números consecutivos:** {padroes['numeros_consecutivos_no_sorteio']['pct_sorteios_com_consecutivo_obs']}% "
            f"(teórico: {padroes['numeros_consecutivos_no_sorteio']['pct_sorteios_com_consecutivo_teo']}%)."
        )


# ==================== PÁGINA 3 — PLANEJADOR FINANCEIRO ====================
elif pagina == "3. Planejador Financeiro":
    st.title("💰 Planejador Financeiro de Bolões")

    st.markdown("**Cenários rápidos de referência:**")
    b1, b2, b3, b4, b5 = st.columns(5)
    if b1.button("R$ 100 / 2 pessoas"):
        st.session_state["orcamento_total"], st.session_state["participantes"] = 100.0, 2
        st.rerun()
    if b2.button("R$ 200 / 4 pessoas (Padrão)"):
        st.session_state["orcamento_total"], st.session_state["participantes"] = 200.0, 4
        st.rerun()
    if b3.button("R$ 300 / 6 pessoas"):
        st.session_state["orcamento_total"], st.session_state["participantes"] = 300.0, 6
        st.rerun()
    if b4.button("R$ 500 / 10 pessoas"):
        st.session_state["orcamento_total"], st.session_state["participantes"] = 500.0, 10
        st.rerun()
    if b5.button("R$ 1.000 / 10 pessoas"):
        st.session_state["orcamento_total"], st.session_state["participantes"] = 1000.0, 10
        st.rerun()

    st.markdown("---")
    c1, c2, c3, c4 = st.columns(4)
    orc_in = c1.number_input("Orçamento total (R$)", 6.0, 500_000.0, float(st.session_state["orcamento_total"]), 10.0, key="pf_orc")
    part_in = c2.number_input("Número de participantes", 1, 100, int(st.session_state["participantes"]), 1, key="pf_part")
    min_d = c3.number_input("Mín. dezenas/aposta", 6, 20, int(st.session_state["min_dezenas"]), 1, key="pf_mind")
    max_d = c4.number_input("Máx. dezenas/aposta", int(min_d), 20, max(int(min_d), int(st.session_state["max_dezenas"])), 1, key="pf_maxd")

    st.session_state["orcamento_total"] = orc_in
    st.session_state["participantes"] = part_in
    st.session_state["min_dezenas"] = min_d
    st.session_state["max_dezenas"] = max_d

    calc = calcular_orcamento_disponivel(orc_in, st.session_state["reserva_despesas"], st.session_state["tarifa_servico_pct"])
    orc_liq = calc["disponivel_valor_facial_apostas"]

    mod_escolhida = st.slider(
        "Simular alocação em modalidade homogênea (dezenas por jogo):",
        min_value=int(min_d),
        max_value=int(max_d),
        value=int(min_d),
    )
    info_m = probabilidades_modalidade(mod_escolhida, st.session_state["preco_simples"])
    qtd_jogos = int(orc_liq // info_m["custo"])
    valor_utilizado = round(qtd_jogos * info_m["custo"], 2)
    saldo_rest = round(orc_liq - valor_utilizado, 2)
    comb_equiv = qtd_jogos * info_m["combinacoes_simples"]
    p_sena = min(1.0, comb_equiv / TOTAL_COMBINACOES_SENA)

    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Orçamento p/ apostas", _fmt_brl(orc_liq))
    m2.metric("Contribuição / pessoa", _fmt_brl(orc_in / part_in))
    m3.metric("Jogos possíveis", f"{qtd_jogos}× ({mod_escolhida} dez.)")
    m4.metric("Combinações equiv.", _fmt_int(comb_equiv))
    m5.metric("Chance de Sena", f"1 em {_fmt_int(round(1/p_sena))}" if p_sena > 0 else "Inviável")
    m6.metric("Saldo não utilizado", _fmt_brl(saldo_rest))

    st.markdown("---")
    _render_recomendacao_automatica(orc_liq, part_in, int(min_d), int(max_d))

    st.markdown("---")
    st.subheader("📋 Formas de Organização (Regras Oficiais CAIXA vs Informal)")
    cols_org = st.columns(3)
    for col, (chave, info) in zip(cols_org, MODALIDADES_ORGANIZACAO.items()):
        with col:
            tag = "✅ Recomendado" if info["recomendado"] else "⚠️ Atenção"
            st.markdown(f"**{info['nome']}** — {tag}")
            st.markdown(f"- **Comprovante:** {info['comprovante']}")
            st.markdown(f"- **Restrições:** {info['restricoes']}")
            st.markdown(f"- **Tarifa:** {info['tarifa']}")


# ==================== PÁGINA 4 — COMPARADOR DE MODALIDADES ====================
elif pagina == "4. Comparador de Modalidades":
    st.title("🔢 Comparador de Modalidades (6 a 20 dezenas)")

    st.markdown(
        "Cada aposta de *n* dezenas contém C(n,6) combinações simples de 6 dezenas e custa "
        "C(n,6) × R$ 6,00 — **exatamente o mesmo preço de C(n,6) jogos simples independentes**. "
        "A diferença está na concentração de prêmios menores e na operação do bolão."
    )

    df_mod = tabela_modalidades(orcamento=orc_disponivel, preco_simples=st.session_state["preco_simples"])
    st.dataframe(df_mod, width="stretch", hide_index=True)

    st.download_button(
        "📥 Exportar tabela de modalidades (CSV)",
        data=df_mod.to_csv(index=False).encode("utf-8"),
        file_name="comparacao_modalidades.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.subheader("Visualização: custo vs. combinações por modalidade")
    fig = px.scatter(
        df_mod,
        x="dezenas",
        y="custo",
        size="combinacoes_simples",
        color="combinacoes_simples",
        color_continuous_scale="Viridis",
        labels={"dezenas": "Dezenas na aposta", "custo": "Custo (R$)", "combinacoes_simples": "Combinações C(n,6)"},
        title="Custo oficial por modalidade (tamanho = combinações internas)",
    )
    fig.update_yaxes(type="log")
    st.plotly_chart(fig, width="stretch")

    st.info(
        "**Leitura correta:** uma aposta de 8 dezenas (R$ 168) equivale em probabilidade de Sena "
        "a 28 jogos simples de R$ 6 (R$ 168). A vantagem prática das múltiplas é concentrar "
        "prêmios de Quina/Quadra (se acertar 4–5 números, paga várias combinações); a desvantagem "
        "é menos volantes independentes e regras mais restritivas de bolão na CAIXA."
    )


# ==================== PÁGINA 5 — GERADOR DE APOSTAS ====================
elif pagina == "5. Gerador de Apostas":
    st.title("🎲 Gerador de Apostas")

    estrat = st.selectbox(
        "Estratégia de geração",
        list(ESTRATEGIAS_DESCRICAO.keys()),
        format_func=lambda k: ESTRATEGIAS_DESCRICAO[k],
    )
    st.caption(ESTRATEGIAS_DESCRICAO[estrat])

    plano_str = st.text_input(
        "Plano de modalidades (ex.: '6:33' ou '8:1,6:10')",
        value="6:33",
        help="Formato: <dezenas>:<quantidade> separadas por vírgula.",
    )

    def _parse_plano(s: str) -> Dict[int, int]:
        plano = {}
        for parte in s.split(","):
            parte = parte.strip()
            if not parte:
                continue
            n, q = parte.split(":")
            plano[int(n)] = int(q)
        return plano

    try:
        plano = _parse_plano(plano_str)
        custo_plano = sum(preco_aposta(n, st.session_state["preco_simples"]) * q for n, q in plano.items())
        if custo_plano > orc_disponivel + 0.011:
            st.error(f"Plano custa {_fmt_brl(custo_plano)} — acima do orçamento disponível ({_fmt_brl(orc_disponivel)}).")
            st.stop()
    except Exception as exc:
        st.error(f"Plano inválido: {exc}")
        st.stop()

    if st.button("🎲 Gerar carteira", type="primary"):
        with st.spinner("Gerando carteira..."):
            cart = gerar_carteira(
                estrategia=estrat,
                plano_modalidades=plano,
                orcamento=orc_disponivel,
                df_freq_completa=df_freq,
                df_freq_recente=df_freq,
                preco_simples=st.session_state["preco_simples"],
                seed=st.session_state["seed_global"],
            )
        st.session_state["ultima_carteira"] = cart
        st.session_state["ultima_estrategia"] = estrat

    if "ultima_carteira" in st.session_state and st.session_state["ultima_carteira"]:
        cart = st.session_state["ultima_carteira"]
        met = metricas_cobertura_carteira(cart, preco_simples=st.session_state["preco_simples"])

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Jogos gerados", met["qtd_jogos"])
        k2.metric("Custo total", _fmt_brl(met["custo_total"]))
        k3.metric("Comb. únicas", _fmt_int(met["combinacoes_unicas"]))
        k4.metric("Dezenas cobertas", f"{met['dezenas_cobertas']}/60")
        k5.metric("Chance de Sena", f"1 em {_fmt_int(round(met['chance_sena_1_em']))}")

        df_cart = pd.DataFrame(
            [
                {
                    "Jogo": i + 1,
                    "Dezenas": formatar_aposta(ap),
                    "Nº dezenas": len(ap),
                    "Comb. internas": combinacoes_simples(len(ap)),
                    "Custo": preco_aposta(len(ap), st.session_state["preco_simples"]),
                }
                for i, ap in enumerate(cart)
            ]
        )
        st.dataframe(df_cart, width="stretch", hide_index=True)

        csv_bytes = df_cart.to_csv(index=False).encode("utf-8")
        c1, c2 = st.columns(2)
        c1.download_button(
            "📥 Exportar jogos (CSV)",
            data=csv_bytes,
            file_name="apostas_geradas.csv",
            mime="text/csv",
        )
        c2.download_button(
            "🖨️ Versão texto p/ volante",
            data="\n".join(f"{formatar_aposta(ap)}" for ap in cart).encode("utf-8"),
            file_name="apostas.txt",
            mime="text/plain",
        )


# ==================== PÁGINA 6 — COMPARADOR DE ESTRATÉGIAS ====================
elif pagina == "6. Comparador de Estratégias":
    st.title("⚖️ Comparador de Estratégias (igualdade de condições)")

    st.markdown(
        "As 6 estratégias são avaliadas com **o mesmo orçamento e o mesmo plano de modalidades** "
        "(apenas jogos de 6 dezenas). A probabilidade de Sena é idêntica para todas — o que muda "
        "é a cobertura descritiva de dezenas, pares e a sobreposição entre apostas."
    )

    plano = {6: int(orc_disponivel // preco_aposta(6, st.session_state["preco_simples"]))}
    if plano[6] <= 0:
        st.error("Orçamento insuficiente para uma aposta simples.")
        st.stop()

    with st.spinner("Gerando e comparando as 6 estratégias..."):
        df_est, carteiras_est = comparar_todas_estrategias(
            orcamento=orc_disponivel,
            plano_modalidades=plano,
            df_freq_completa=df_freq,
            df_freq_recente=df_freq,
            preco_simples=st.session_state["preco_simples"],
            seed=st.session_state["seed_global"],
        )

    st.dataframe(df_est, width="stretch", hide_index=True)

    col_a, col_b = st.columns(2)
    with col_a:
        fig1 = px.bar(
            df_est.sort_values("dezenas_cobertas"),
            x="dezenas_cobertas",
            y="estrategia",
            orientation="h",
            title="Dezenas cobertas (de 60)",
            labels={"dezenas_cobertas": "Dezenas cobertas", "estrategia": ""},
        )
        st.plotly_chart(fig1, width="stretch")
    with col_b:
        fig2 = px.bar(
            df_est.sort_values("sobreposicao_media"),
            x="sobreposicao_media",
            y="estrategia",
            orientation="h",
            title="Sobreposição média entre apostas",
            labels={"sobreposicao_media": "Sobreposição média", "estrategia": ""},
        )
        st.plotly_chart(fig2, width="stretch")

    st.info(
        "**Honestidade matemática:** frequência histórica não altera a probabilidade futura. "
        "Todas as estratégias têm P(Sena) = nº de combinações únicas / 50.063.860. "
        "Escolha a que preferir operacionalmente — a diferença é de cobertura, não de chance."
    )


# ==================== PÁGINA 7 — SIMULADOR MONTE CARLO ====================
elif pagina == "7. Simulador Monte Carlo":
    st.title("🎰 Simulador Monte Carlo")

    st.markdown(
        f"Simula concursos aleatórios uniformes de 6 dezenas (sem reposição) contra a carteira "
        f"escolhida. Padrão: **100.000 sorteios** vetorizados."
    )

    fonte_cart = st.radio(
        "Fonte da carteira",
        ["Usar carteira da Página 5 (se gerada)", "Usar carteira aleatória simples", "Usar recomendação do otimizador"],
        horizontal=True,
    )

    n_sim = st.number_input("Número de sorteios", 10_000, 1_000_000, 100_000, 10_000)

    carteiras_sim: Dict[str, List] = {}
    if fonte_cart.startswith("Usar carteira da Página 5") and st.session_state.get("ultima_carteira"):
        carteiras_sim["Carteira gerada (Pág. 5)"] = st.session_state["ultima_carteira"]
        carteiras_sim["Aleatória simples (mesmo nº de jogos)"] = gerar_carteira(
            "aleatoria",
            {6: len(st.session_state["ultima_carteira"])},
            orcamento=orc_disponivel,
            preco_simples=st.session_state["preco_simples"],
            seed=st.session_state["seed_global"] + 999,
        )
    elif fonte_cart.startswith("Usar recomendação"):
        rec = comparar_cenarios_e_recomendar(
            orcamento=orc_disponivel,
            participantes=int(st.session_state["participantes"]),
            df_freq_completa=df_freq,
            preco_simples=st.session_state["preco_simples"],
            seed=st.session_state["seed_global"],
        )
        cod = rec["explicacao"]["codigo_recomendado"]
        carteiras_sim[f"Recomendada (Cen. {cod})"] = rec["carteiras"][cod]
        carteiras_sim["Aleatória simples (mesmo nº de jogos)"] = gerar_carteira(
            "aleatoria",
            {6: len(rec["carteiras"][cod])},
            orcamento=orc_disponivel,
            preco_simples=st.session_state["preco_simples"],
            seed=st.session_state["seed_global"] + 999,
        )
    else:
        q = int(orc_disponivel // preco_aposta(6, st.session_state["preco_simples"]))
        carteiras_sim["Aleatória simples"] = gerar_carteira(
            "aleatoria", {6: q}, orcamento=orc_disponivel,
            preco_simples=st.session_state["preco_simples"], seed=st.session_state["seed_global"],
        )
        carteiras_sim["Otimização combinatória"] = gerar_carteira(
            "otimizacao_combinatoria", {6: q}, orcamento=orc_disponivel,
            preco_simples=st.session_state["preco_simples"], seed=st.session_state["seed_global"],
        )

    if st.button("▶️ Rodar simulação", type="primary"):
        with st.spinner(f"Simulando {n_sim:,} concursos...".replace(",", ".")):
            df_sim, detalhes_sim = simular_varias_carteiras(
                carteiras_sim, n_sorteios=int(n_sim), seed=st.session_state["seed_global"],
            )
        st.session_state["df_sim_recente"] = df_sim
        st.session_state["detalhes_sim"] = detalhes_sim

    if "df_sim_recente" in st.session_state:
        df_sim = st.session_state["df_sim_recente"]
        detalhes_sim = st.session_state["detalhes_sim"]
        st.dataframe(df_sim, width="stretch", hide_index=True)

        st.markdown(
            "**Observação matemática importante:** note como cenários com o mesmo número de combinações "
            "compradas convergem para a **mesma média de Quadras por sorteio** (linearidade da esperança), "
            "mas cenários com apostas múltiplas têm **menor chance de acertar ao menos uma Quadra**, "
            "compensada por ganharem **múltiplas Quadras de uma só vez** quando acertam!"
        )

        primeira_chave = list(detalhes_sim.keys())[-1]
        dist_max = detalhes_sim[primeira_chave]["distribuicao_max_acertos"]
        df_dist = pd.DataFrame({"Máximo de acertos": list(dist_max.keys()), "Sorteios": list(dist_max.values())})
        fig_d = px.bar(
            df_dist,
            x="Máximo de acertos",
            y="Sorteios",
            text="Sorteios",
            title=f"Distribuição do Máximo de Acertos por Sorteio — {primeira_chave}",
        )
        st.plotly_chart(fig_d, width="stretch")


# ==================== PÁGINA 8 — GESTÃO DO BOLÃO ====================
elif pagina == "8. Gestão do Bolão":
    st.title("👥 Gestão de Participantes, Cotas e Rateio de Prêmios")

    st.markdown("Edite os participantes, contribuições individuais e cotas abaixo:")
    df_edit = st.data_editor(
        st.session_state["df_participantes"],
        num_rows="dynamic",
        width="stretch",
    )
    st.session_state["df_participantes"] = df_edit

    p1, p2, p3 = st.columns(3)
    premio_sena = p1.number_input("Cenário Prêmio Sena (R$)", 1_000_000.0, 5_000_000_000.0, 1_000_000_000.0, 10_000_000.0)
    premio_quina = p2.number_input("Cenário Prêmio Quina (R$)", 1_000.0, 10_000_000.0, 50_000.0, 5_000.0)
    premio_quadra = p3.number_input("Cenário Prêmio Quadra (R$)", 100.0, 100_000.0, 1_000.0, 100.0)

    if not df_edit.empty and df_edit["contribuicao"].sum() > 0:
        total_arrecadado = float(df_edit["contribuicao"].sum())
        custo_efetivo = (total_arrecadado // st.session_state["preco_simples"]) * st.session_state["preco_simples"]
        df_rateio = montar_tabela_participantes(
            df_edit.to_dict(orient="records"),
            custo_total_bolao=custo_efetivo,
            premio_simulado_sena=premio_sena,
            premio_simulado_quina=premio_quina,
            premio_simulado_quadra=premio_quadra,
        )
        st.dataframe(df_rateio, width="stretch", hide_index=True)

        st.download_button(
            "📥 Exportar Relação de Participantes e Cotas (CSV)",
            data=df_rateio.to_csv(index=False).encode("utf-8"),
            file_name="participacao_bolao.csv",
            mime="text/csv",
        )

    st.markdown("---")
    st.subheader("🧾 Plano de Recibos Bolão CAIXA")
    st.markdown(
        "Gera o plano de divisão da carteira da Página 5 (ou recomendação) em recibos "
        "compatíveis com as regras oficiais (máx. 10 apostas/recibo, mesma qtd. de dezenas)."
    )
    cart_recibos = st.session_state.get("ultima_carteira")
    if cart_recibos:
        n_cotas_rec = st.number_input("Cotas do bolão", 1, 100, int(st.session_state["participantes"]), 1, key="rec_cotas")
        tarifa_rec = st.number_input("Tarifa de serviço (%)", 0.0, 35.0, float(st.session_state["tarifa_servico_pct"]), 1.0, key="rec_tarifa")
        plano_rec = planejar_recibos_bolao_caixa(
            cart_recibos,
            n_cotas=int(n_cotas_rec),
            preco_simples=st.session_state["preco_simples"],
            tarifa_servico_pct=tarifa_rec,
        )
        st.dataframe(plano_rec["recibos"].drop(columns=["apostas"]), width="stretch", hide_index=True)
        st.caption(plano_rec["observacao"])
        if not plano_rec["todos_atendem_caixa"]:
            st.warning("Alguns recibos não atendem integralmente às regras do Bolão CAIXA — verifique a coluna 'alertas'.")
    else:
        st.info("Gere uma carteira na Página 5 primeiro.")


# ==================== PÁGINA 9 — HISTÓRICO E AUDITORIA ====================
elif pagina == "9. Histórico e Auditoria":
    st.title("🔎 Histórico, Auditoria e Exportação de Relatórios")

    col_up1, col_up2 = st.columns([2, 3])
    with col_up1:
        if st.button("📥 Atualizar Histórico Oficial da CAIXA", type="primary"):
            prog = st.progress(0.0, text="Conectando à API oficial da CAIXA...")
            ok, msg, aud = atualizar_historico_caixa(
                callback_progresso=lambda frac, c: prog.progress(min(1.0, frac), text=f"Baixando concurso {c}...")
            )
            prog.empty()
            if ok:
                st.success(msg)
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(msg)
    with col_up2:
        st.markdown(f"**Modo atual da base:** `{modo_base}`")
        st.markdown(f"**Última validação:** `{metadata.get('ultima_atualizacao', 'N/A')}`")
        st.markdown(f"**SHA-256 pesquisa prévia:** `{metadata.get('pesquisa_previa_sha256', '')[:20]}...`")

    st.markdown("### Divergências Documentadas na Pesquisa Prévia")
    for div in pesquisa["divergencias_documentadas"]:
        st.markdown(f"- {div}")

    st.markdown("### Base Histórica Atual (Tratada)")
    if not df_hist.empty:
        c_min_f, c_max_f = int(df_hist["concurso"].min()), int(df_hist["concurso"].max())
        if c_min_f < c_max_f:
            faixa = st.slider("Filtrar concursos:", c_min_f, c_max_f, (max(c_min_f, c_max_f - 100), c_max_f))
            df_f = df_hist[(df_hist["concurso"] >= faixa[0]) & (df_hist["concurso"] <= faixa[1])]
        else:
            df_f = df_hist
        st.dataframe(df_f.sort_values("concurso", ascending=False), width="stretch", hide_index=True)

    st.markdown("### Exportação de Relatório Estatístico Completo (PDF)")
    if st.button("📄 Gerar Relatório Estatístico em PDF"):
        with st.spinner("Gerando relatório PDF..."):
            rec = comparar_cenarios_e_recomendar(
                orcamento=orc_disponivel,
                participantes=st.session_state["participantes"],
                df_freq_completa=df_freq,
                df_freq_recente=df_freq,
                preco_simples=st.session_state["preco_simples"],
                seed=st.session_state["seed_global"],
            )
            df_est, _ = comparar_todas_estrategias(
                orcamento=orc_disponivel,
                df_freq_completa=df_freq,
                df_freq_recente=df_freq,
                preco_simples=st.session_state["preco_simples"],
                seed=st.session_state["seed_global"],
            )
            cart_sim = {f"Cen. {k}": v for k, v in rec["carteiras"].items()}
            df_sim_pdf, _ = simular_varias_carteiras(cart_sim, n_sorteios=100_000, seed=st.session_state["seed_global"])
            cod_rec = rec["explicacao"]["codigo_recomendado"]
            recibos_pdf = planejar_recibos_bolao_caixa(
                rec["carteiras"][cod_rec],
                n_cotas=st.session_state["participantes"],
                preco_simples=st.session_state["preco_simples"],
                tarifa_servico_pct=st.session_state["tarifa_servico_pct"],
            )
            pdf_out = localizar_raiz_projeto() / "results" / "relatorio_estatistico.pdf"
            gerar_relatorio_estatistico_pdf(
                caminho_pdf=pdf_out,
                df_freq=df_freq,
                teste_global=teste_q,
                mc_uniformidade=mc_unif,
                recomendacao=rec,
                df_estrategias=df_est,
                df_sim_carteiras=df_sim_pdf,
                plano_recibos=recibos_pdf,
                metadata=metadata,
            )
        st.download_button(
            "📥 Baixar relatorio_estatistico.pdf",
            data=pdf_out.read_bytes(),
            file_name="relatorio_estatistico.pdf",
            mime="application/pdf",
        )

# ==================== PÁGINA 10 — PRÊMIOS E VALOR ESPERADO ====================
elif pagina == "10. Prêmios e Valor Esperado":
    pagina_premios()

# ==================== PÁGINA 11 — POPULARIDADE E RATEIO ====================
elif pagina == "11. Popularidade e Rateio":
    pagina_popularidade()

# ==================== PÁGINA 12 — RODAS COM GARANTIA ====================
elif pagina == "12. Rodas com Garantia":
    pagina_rodas()

# ==================== PÁGINA 13 — TESTES DE ALEATORIEDADE ====================
elif pagina == "13. Testes de Aleatoriedade":
    pagina_aleatoriedade()
