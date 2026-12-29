"""
Módulo otimizador de composições e recomendação automática de bolões.

Gera e compara automaticamente os cenários de alocação de orçamento (Cenários A a F),
constrói a recomendação fundamentada "Qual a melhor composição para o meu bolão?",
e declara explicitamente quando cenários distintos possuem exatamente a mesma
probabilidade matemática de Sena.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from modules.combinatoria import metricas_cobertura_carteira
from modules.gerador_apostas import ESTRATEGIAS_DESCRICAO, gerar_carteira
from modules.probabilidades import (
    MAX_DEZENAS_APOSTA,
    MIN_DEZENAS_APOSTA,
    PRECO_APOSTA_SIMPLES_PADRAO,
    TOTAL_COMBINACOES_SENA,
    combinacoes_simples,
    preco_aposta,
)


def gerar_cenarios_orcamento(
    orcamento: float,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    min_dezenas: int = MIN_DEZENAS_APOSTA,
    max_dezenas: int = MAX_DEZENAS_APOSTA,
) -> List[Dict[str, Any]]:
    """
    Constrói automaticamente os cenários comparativos (A a F) respeitando estritamente
    o orçamento disponível e os limites [min_dezenas, max_dezenas].
    """
    if orcamento < 0:
        raise ValueError("Orçamento não pode ser negativo.")

    p6 = preco_aposta(6, preco_simples)
    p7 = preco_aposta(7, preco_simples)
    p8 = preco_aposta(8, preco_simples)
    p9 = preco_aposta(9, preco_simples)

    cenarios: List[Dict[str, Any]] = []

    def _add(
        codigo: str,
        nome: str,
        plano: Dict[int, int],
        estrategia: str,
        observacao: str = "",
        viavel: bool = True,
    ) -> None:
        plano_limpo = {k: v for k, v in plano.items() if v > 0}
        custo = round(sum(preco_aposta(k, preco_simples) * v for k, v in plano_limpo.items()), 2)
        saldo = round(orcamento - custo, 2)
        comb = sum(combinacoes_simples(k) * v for k, v in plano_limpo.items())
        qtd_jogos = sum(plano_limpo.values())
        cenarios.append(
            {
                "codigo": codigo,
                "nome": nome,
                "plano": plano_limpo,
                "estrategia": estrategia,
                "viavel": viavel and qtd_jogos > 0 and custo <= orcamento + 1e-9,
                "custo": custo,
                "saldo": saldo,
                "aproveitamento_pct": round((custo / orcamento * 100.0) if orcamento > 0 else 0.0, 2),
                "qtd_jogos": qtd_jogos,
                "combinacoes_teoricas": comb,
                "descricao_plano": _formatar_plano(plano_limpo) if plano_limpo else "Inviável neste orçamento",
                "observacao": observacao,
            }
        )

    # Cenário A — Somente apostas simples de 6 dezenas (aleatória)
    if min_dezenas <= 6 <= max_dezenas:
        q6 = int(orcamento // p6)
        _add(
            "A",
            "Aleatória simples (somente 6 dezenas)",
            {6: q6},
            "aleatoria",
            "Máximo número de combinações simples em volantes independentes; fácil de dividir em recibos de 6 dezenas.",
            viavel=q6 > 0,
        )

    # Cenário B — Aposta(s) de 8 dezenas + complementação com simples
    if min_dezenas <= 8 <= max_dezenas and orcamento >= p8:
        q8 = int(orcamento // p8)
        resto_b = orcamento - q8 * p8
        q6_b = int(resto_b // p6) if min_dezenas <= 6 else 0
        _add(
            "B",
            "Aposta de 8 dezenas + simples",
            {8: q8, 6: q6_b},
            "otimizacao_combinatoria",
            "Concentra 28 combinações por volante de 8 dezenas (gera múltiplos prêmios de Quina/Quadra se acertar), mas exige recibos separados por modalidade no Bolão CAIXA.",
        )
    else:
        _add(
            "B",
            "Aposta de 8 dezenas + simples",
            {},
            "otimizacao_combinatoria",
            f"Requer ao menos R$ {p8:,.2f} para uma aposta de 8 dezenas.",
            viavel=False,
        )

    # Cenário C — Apostas de 7 dezenas (com ou sem complementação)
    if min_dezenas <= 7 <= max_dezenas and orcamento >= p7:
        q7 = int(orcamento // p7)
        _add(
            "C",
            "Somente apostas de 7 dezenas",
            {7: q7},
            "diversificacao",
            "Mantém todos os volantes na mesma modalidade (facilita registro em bolão oficial de 7 dezenas), porém deixa saldo maior não utilizado.",
        )
    else:
        _add(
            "C",
            "Somente apostas de 7 dezenas",
            {},
            "diversificacao",
            f"Requer ao menos R$ {p7:,.2f} para uma aposta de 7 dezenas.",
            viavel=False,
        )

    # Cenário D — Aposta de 9 dezenas + complementação (quando viável)
    if min_dezenas <= 9 <= max_dezenas and orcamento >= p9:
        q9 = int(orcamento // p9)
        resto_d = orcamento - q9 * p9
        q6_d = int(resto_d // p6) if min_dezenas <= 6 else 0
        _add(
            "D",
            "Aposta de 9 dezenas + simples",
            {9: q9, 6: q6_d},
            "otimizacao_combinatoria",
            "Concentra 84 combinações por volante de 9 dezenas; forte multiplicação de prêmios menores quando acerta, menor espalhamento de dezenas.",
        )
    else:
        _add(
            "D",
            "Aposta de 9 dezenas + simples",
            {},
            "otimizacao_combinatoria",
            f"Inviável neste orçamento (mínimo R$ {p9:,.2f} para 9 dezenas).",
            viavel=False,
        )

    # Cenário E — Distribuição mista (ex.: metade em 7 dezenas + complemento em 6 dezenas)
    if min_dezenas <= 6 and max_dezenas >= 7 and orcamento >= p7 + p6:
        q7_m = max(1, int((orcamento * 0.45) // p7))
        if q7_m * p7 > orcamento:
            q7_m = int(orcamento // p7)
        q6_m = int((orcamento - q7_m * p7) // p6)
        _add(
            "E",
            "Estratégia mista (7 dezenas + simples)",
            {7: q7_m, 6: q6_m},
            "mista",
            "Equilibra apostas múltiplas de 7 dezenas com jogos simples complementares; exige separar recibos por modalidade no Bolão CAIXA.",
        )
    else:
        _add(
            "E",
            "Estratégia mista (7 dezenas + simples)",
            {},
            "mista",
            f"Requer orçamento mínimo de R$ {p7 + p6:,.2f}.",
            viavel=False,
        )

    # Cenário F — Carteira Otimizada Combinatoriamente (maximiza combinações únicas, diversidade e cobertura das 60 dezenas)
    if min_dezenas <= 6 <= max_dezenas:
        q6_f = int(orcamento // p6)
        _add(
            "F",
            "Carteira otimizada (combinações únicas + máxima cobertura)",
            {6: q6_f},
            "otimizacao_combinatoria",
            "Maximiza combinações únicas de 6 dezenas, cobre o máximo de dezenas/pares com baixa sobreposição e permite registro padronizado em recibos oficiais de 6 dezenas.",
            viavel=q6_f > 0,
        )
    else:
        n_base = min_dezenas
        q_base = int(orcamento // preco_aposta(n_base, preco_simples))
        _add(
            "F",
            f"Carteira otimizada ({n_base} dezenas)",
            {n_base: q_base},
            "otimizacao_combinatoria",
            f"Melhor distribuição combinatória dentro da restrição mínima de {n_base} dezenas.",
            viavel=q_base > 0,
        )

    return cenarios


def _formatar_plano(plano: Dict[int, int]) -> str:
    partes = [f"{qtd}× {dez} dez." for dez, qtd in sorted(plano.items(), reverse=True) if qtd > 0]
    return " + ".join(partes) if partes else "Nenhum jogo"


def comparar_cenarios_e_recomendar(
    orcamento: float,
    participantes: int = 4,
    df_freq_completa: Optional[pd.DataFrame] = None,
    df_freq_recente: Optional[pd.DataFrame] = None,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    min_dezenas: int = MIN_DEZENAS_APOSTA,
    max_dezenas: int = MAX_DEZENAS_APOSTA,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Executa a análise completa da seção 'Qual a melhor composição para o meu bolão?'.

    Gera carteiras reais (sem inventar valores) para todos os cenários viáveis,
    calcula métricas combinatórias e probabilísticas exatas e produz um parecer técnico
    transparente explicando trade-offs.
    """
    cenarios = gerar_cenarios_orcamento(
        orcamento=orcamento,
        preco_simples=preco_simples,
        min_dezenas=min_dezenas,
        max_dezenas=max_dezenas,
    )

    linhas_tabela: List[Dict[str, Any]] = []
    carteiras_por_codigo: Dict[str, List[Tuple[int, ...]]] = {}

    for idx, cen in enumerate(cenarios):
        if not cen["viavel"]:
            linhas_tabela.append(
                {
                    "Código": cen["codigo"],
                    "Estratégia": cen["nome"],
                    "Composição": cen["descricao_plano"],
                    "Viável": False,
                    "Custo (R$)": 0.0,
                    "Saldo (R$)": round(orcamento, 2),
                    "Jogos": 0,
                    "Combinações únicas": 0,
                    "Dezenas cobertas": 0,
                    "Pares únicos": 0,
                    "Sobreposição máx.": 0,
                    "Chance de Sena": "Inviável",
                    "p_sena": 0.0,
                    "Observação": cen["observacao"],
                }
            )
            continue

        carteira = gerar_carteira(
            estrategia=cen["estrategia"],
            plano_modalidades=cen["plano"],
            orcamento=orcamento,
            df_freq_completa=df_freq_completa,
            df_freq_recente=df_freq_recente,
            preco_simples=preco_simples,
            seed=seed + idx * 17,
        )
        carteiras_por_codigo[cen["codigo"]] = carteira
        met = metricas_cobertura_carteira(carteira, preco_simples=preco_simples)

        chance_txt = (
            f"1 em {met['chance_sena_1_em']:,.0f}".replace(",", ".")
            if met["combinacoes_unicas"] > 0
            else "—"
        )
        linhas_tabela.append(
            {
                "Código": cen["codigo"],
                "Estratégia": cen["nome"],
                "Composição": cen["descricao_plano"],
                "Viável": True,
                "Custo (R$)": met["custo_total"],
                "Saldo (R$)": round(orcamento - met["custo_total"], 2),
                "Jogos": met["qtd_jogos"],
                "Combinações únicas": met["combinacoes_unicas"],
                "Dezenas cobertas": met["dezenas_cobertas"],
                "Pares únicos": met["pares_unicos"],
                "Sobreposição máx.": met["sobreposicao_maxima"],
                "Chance de Sena": chance_txt,
                "p_sena": met["p_sena"],
                "Observação": cen["observacao"],
            }
        )

    df_comp = pd.DataFrame(linhas_tabela)
    viaveis = df_comp[df_comp["Viável"]].copy()

    if not viaveis.empty:
        max_comb = int(viaveis["Combinações únicas"].max())
        empatados_sena = viaveis[viaveis["Combinações únicas"] == max_comb]["Estratégia"].tolist()
        melhor_cobertura = viaveis.sort_values(
            ["Combinações únicas", "Dezenas cobertas", "Pares únicos", "Sobreposição máx."],
            ascending=[False, False, False, True],
        ).iloc[0]
    else:
        max_comb = 0
        empatados_sena = []
        melhor_cobertura = None

    custo_por_pessoa = round(
        (float(melhor_cobertura["Custo (R$)"]) / participantes) if (melhor_cobertura is not None and participantes > 0) else 0.0,
        2,
    )

    explicacao = {
        "mesma_probabilidade_sena": len(empatados_sena) > 1,
        "empatados_sena": empatados_sena,
        "max_combinacoes_unicas": max_comb,
        "chance_sena_max": (
            f"1 em {TOTAL_COMBINACOES_SENA / max_comb:,.0f}".replace(",", ".") if max_comb > 0 else "N/A"
        ),
        "recomendacao_principal": (
            str(melhor_cobertura["Estratégia"]) if melhor_cobertura is not None else "Orçamento insuficiente"
        ),
        "codigo_recomendado": str(melhor_cobertura["Código"]) if melhor_cobertura is not None else None,
        "custo_recomendado": float(melhor_cobertura["Custo (R$)"]) if melhor_cobertura is not None else 0.0,
        "custo_por_pessoa_recomendado": custo_por_pessoa,
        "pontos_chave": [
            (
                f"Empate matemático na Sena: os cenários {', '.join(empatados_sena)} compram todos "
                f"{max_comb} combinações simples distintas, resultando exatamente na mesma probabilidade "
                f"de Sena ({f'1 em {TOTAL_COMBINACOES_SENA / max_comb:,.0f}'.replace(',', '.')})."
                if len(empatados_sena) > 1 and max_comb > 0
                else (
                    f"Máximo de combinações únicas alcançável neste orçamento: {max_comb}."
                    if max_comb > 0
                    else "Orçamento insuficiente para registrar ao menos uma aposta na faixa de dezenas escolhida."
                )
            ),
            (
                f"Máxima diversidade e cobertura: '{melhor_cobertura['Estratégia']}' cobre "
                f"{int(melhor_cobertura['Dezenas cobertas'])}/60 dezenas e {int(melhor_cobertura['Pares únicos'])} pares únicos, "
                f"com sobreposição máxima de apenas {int(melhor_cobertura['Sobreposição máx.'])} dezenas entre jogos."
                if melhor_cobertura is not None
                else "Ajuste o orçamento ou a quantidade mínima de dezenas."
            ),
            (
                "Diferença nas premiações menores (Quina e Quadra): apostas múltiplas (7, 8 ou 9 dezenas) "
                "concentram várias combinações nas mesmas dezenas — se acertarem 4 ou 5 números, pagam "
                "múltiplas Quadras/Quinas simultaneamente; em contrapartida, jogos simples bem diversificados "
                "espalham o risco em mais dezenas e oferecem maior probabilidade de obter ao menos uma Quadra, "
                "mantendo o mesmo valor esperado total de prêmios por combinação."
            ),
            (
                "Simplicidade operacional no Bolão CAIXA: todas as apostas dentro de um mesmo recibo de Bolão "
                "oficial precisam ter a mesma quantidade de dezenas (até 10 jogos por recibo). Composições "
                "homogêneas (ex.: somente 6 dezenas) são mais simples de dividir em recibos oficiais com cotas "
                "individuais do que composições mistas."
            ),
        ],
    }

    return {
        "tabela": df_comp,
        "carteiras": carteiras_por_codigo,
        "explicacao": explicacao,
    }


def comparar_todas_estrategias(
    orcamento: float,
    plano_modalidades: Optional[Dict[int, int]] = None,
    df_freq_completa: Optional[pd.DataFrame] = None,
    df_freq_recente: Optional[pd.DataFrame] = None,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    seed: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, List[Tuple[int, ...]]]]:
    """
    Compara as 6 estratégias em estrita igualdade de condições (mesmo orçamento e mesmo
    plano de modalidades).
    """
    if plano_modalidades is None:
        q6 = int(orcamento // preco_aposta(6, preco_simples))
        plano_modalidades = {6: q6} if q6 > 0 else {}

    linhas = []
    carteiras: Dict[str, List[Tuple[int, ...]]] = {}

    for idx, (chave, rotulo) in enumerate(ESTRATEGIAS_DESCRICAO.items()):
        cart = gerar_carteira(
            estrategia=chave,
            plano_modalidades=plano_modalidades,
            orcamento=orcamento,
            df_freq_completa=df_freq_completa,
            df_freq_recente=df_freq_recente,
            preco_simples=preco_simples,
            seed=seed + idx * 31,
        )
        carteiras[chave] = cart
        m = metricas_cobertura_carteira(cart, preco_simples=preco_simples)
        linhas.append(
            {
                "chave": chave,
                "estrategia": rotulo,
                "custo_total": m["custo_total"],
                "qtd_jogos": m["qtd_jogos"],
                "combinacoes_compradas": m["combinacoes_compradas"],
                "combinacoes_unicas": m["combinacoes_unicas"],
                "combinacoes_repetidas": m["combinacoes_repetidas"],
                "dezenas_cobertas": m["dezenas_cobertas"],
                "cobertura_dezenas_pct": m["cobertura_dezenas_pct"],
                "pares_unicos": m["pares_unicos"],
                "cobertura_pares_pct": m["cobertura_pares_pct"],
                "trincas_unicas": m["trincas_unicas"],
                "sobreposicao_media": m["sobreposicao_media"],
                "sobreposicao_maxima": m["sobreposicao_maxima"],
                "desvio_uso_dezenas": m["desvio_uso_dezenas"],
                "p_sena": m["p_sena"],
                "chance_sena_1_em": m["chance_sena_1_em"],
            }
        )

    return pd.DataFrame(linhas), carteiras
