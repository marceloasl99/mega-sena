"""
Módulo de matemática combinatória e probabilidades exatas da Mega-Sena.

Todas as fórmulas utilizam aritmética combinatória exata (hipergeométrica e
coeficientes binomiais), distinguindo explicitamente:
- Probabilidade de obter ao menos um prêmio em cada faixa;
- Quantidade múltipla de prêmios em apostas de 7 a 20 dezenas;
- Número esperado de prêmios (linearidade da esperança).

Referência de regras e preço vigente: CAIXA Loterias (aposta simples = R$ 6,00,
confirmado em pesquisa_previa_mega_sena_2026.md).
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

import pandas as pd

UNIVERSO_DEZENAS = 60
DEZENAS_SORTEADAS = 6
MIN_DEZENAS_APOSTA = 6
MAX_DEZENAS_APOSTA = 20
TOTAL_COMBINACOES_SENA = math.comb(UNIVERSO_DEZENAS, DEZENAS_SORTEADAS)  # 50.063.860
PRECO_APOSTA_SIMPLES_PADRAO = 6.00  # Valor oficial vigente CAIXA (dez/2026)

# Probabilidades marginais de uma aposta simples de 6 dezenas (exatas, hipergeométricas)
P_SENA_SIMPLES = 1.0 / TOTAL_COMBINACOES_SENA
P_QUINA_SIMPLES = (
    math.comb(6, 5) * math.comb(54, 1) / TOTAL_COMBINACOES_SENA
)  # 324 / 50.063.860
P_QUADRA_SIMPLES = (
    math.comb(6, 4) * math.comb(54, 2) / TOTAL_COMBINACOES_SENA
)  # 13.995 / 50.063.860


def combinacoes_simples(n_dezenas: int) -> int:
    """Retorna C(n, 6), número de combinações simples de 6 dezenas em uma aposta de n dezenas."""
    if not isinstance(n_dezenas, (int,)) or isinstance(n_dezenas, bool):
        raise TypeError("n_dezenas deve ser um inteiro.")
    if n_dezenas < MIN_DEZENAS_APOSTA or n_dezenas > MAX_DEZENAS_APOSTA:
        raise ValueError(
            f"n_dezenas deve estar entre {MIN_DEZENAS_APOSTA} e {MAX_DEZENAS_APOSTA}. Recebido: {n_dezenas}"
        )
    return math.comb(n_dezenas, DEZENAS_SORTEADAS)


def preco_aposta(n_dezenas: int, preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO) -> float:
    """Calcula o preço oficial de uma aposta de n_dezenas com base no preço da aposta simples."""
    if preco_simples <= 0:
        raise ValueError("preco_simples deve ser estritamente positivo.")
    return round(combinacoes_simples(n_dezenas) * float(preco_simples), 2)


def prob_exata_acertos(n_dezenas: int, k_acertos: int) -> float:
    """
    Probabilidade hipergeométrica exata de acertar exatamente k_acertos dentre os 6 sorteados
    em uma única aposta de n_dezenas (entre 60).
    """
    if n_dezenas < MIN_DEZENAS_APOSTA or n_dezenas > MAX_DEZENAS_APOSTA:
        raise ValueError(f"n_dezenas fora do intervalo [{MIN_DEZENAS_APOSTA}, {MAX_DEZENAS_APOSTA}].")
    if k_acertos < 0 or k_acertos > DEZENAS_SORTEADAS:
        return 0.0
    if k_acertos > n_dezenas or (DEZENAS_SORTEADAS - k_acertos) > (UNIVERSO_DEZENAS - n_dezenas):
        return 0.0
    favoraveis = math.comb(n_dezenas, k_acertos) * math.comb(
        UNIVERSO_DEZENAS - n_dezenas, DEZENAS_SORTEADAS - k_acertos
    )
    return favoraveis / TOTAL_COMBINACOES_SENA


def premios_multiplos_por_acerto(n_dezenas: int, k_acertos: int) -> Dict[str, int]:
    """
    Calcula a quantidade EXATA de prêmios (Sena, Quina e Quadra) ganhos por uma única aposta
    de n_dezenas quando ela acerta exatamente k_acertos das 6 dezenas sorteadas.

    Em uma aposta de n dezenas, cada subconjunto de 6 dezenas forma uma combinação simples:
    - Senas:   C(k, 6) * C(n - k, 0)
    - Quinas:  C(k, 5) * C(n - k, 1)
    - Quadras: C(k, 4) * C(n - k, 2)
    """
    if n_dezenas < MIN_DEZENAS_APOSTA or n_dezenas > MAX_DEZENAS_APOSTA:
        raise ValueError(f"n_dezenas fora do intervalo [{MIN_DEZENAS_APOSTA}, {MAX_DEZENAS_APOSTA}].")
    if k_acertos < 4 or k_acertos > 6:
        return {"sena": 0, "quina": 0, "quadra": 0}
    senas = math.comb(k_acertos, 6) * math.comb(n_dezenas - k_acertos, 0) if k_acertos >= 6 else 0
    quinas = math.comb(k_acertos, 5) * math.comb(n_dezenas - k_acertos, 1) if k_acertos >= 5 else 0
    quadras = math.comb(k_acertos, 4) * math.comb(n_dezenas - k_acertos, 2) if k_acertos >= 4 else 0
    return {"sena": int(senas), "quina": int(quinas), "quadra": int(quadras)}


def probabilidades_modalidade(
    n_dezenas: int,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> Dict[str, object]:
    """
    Retorna todas as métricas probabilísticas e financeiras EXATAS de uma aposta
    de n_dezenas (6 a 20): custo, combinações internas, probabilidades por faixa
    de prêmio (ao menos um prêmio e exatamente k acertos) e valores esperados.
    """
    n = int(n_dezenas)
    comb = combinacoes_simples(n)
    custo = preco_aposta(n, preco_simples)

    p_sena = prob_exata_acertos(n, 6)
    p_quina = prob_exata_acertos(n, 5)
    p_quadra = prob_exata_acertos(n, 4)
    p_3 = prob_exata_acertos(n, 3)  # "terno" — não pontua, mas relevante para métricas
    p_any = p_sena + p_quina + p_quadra

    # Valores esperados de prêmios por aposta (linearidade da esperança sobre k = 4, 5, 6)
    exp_sena = exp_quina = exp_quadra = 0.0
    for k in (4, 5, 6):
        pk = prob_exata_acertos(n, k)
        mult = premios_multiplos_por_acerto(n, k)
        exp_sena += pk * mult["sena"]
        exp_quina += pk * mult["quina"]
        exp_quadra += pk * mult["quadra"]

    m6 = premios_multiplos_por_acerto(n, 6)
    m5 = premios_multiplos_por_acerto(n, 5)
    m4 = premios_multiplos_por_acerto(n, 4)

    return {
        "dezenas": n,
        "tipo": "simples (6 dezenas)" if n == 6 else f"{n} dezenas",
        "combinacoes_simples": comb,
        "custo": custo,
        "custo_por_combinacao": round(custo / comb, 6) if comb else 0.0,
        "p_sena": p_sena,
        "p_quina": p_quina,
        "p_quadra": p_quadra,
        "p_3_acertos": p_3,
        "p_qualquer_premio": p_any,
        "chance_sena_1_em": (1.0 / p_sena) if p_sena > 0 else float("inf"),
        "chance_quina_1_em": (1.0 / p_quina) if p_quina > 0 else float("inf"),
        "chance_quadra_1_em": (1.0 / p_quadra) if p_quadra > 0 else float("inf"),
        "chance_qualquer_premio_1_em": (1.0 / p_any) if p_any > 0 else float("inf"),
        "esperado_senas": exp_sena,
        "esperado_quinas": exp_quina,
        "esperado_quadras": exp_quadra,
        "premios_se_acertar_6": f"{m6['sena']}S + {m6['quina']}Qi + {m6['quadra']}Qd",
        "premios_se_acertar_5": f"{m5['quina']}Qi + {m5['quadra']}Qd",
        "premios_se_acertar_4": f"{m4['quadra']}Qd",
    }


def tabela_modalidades(
    orcamento: Optional[float] = None,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    min_dezenas: int = MIN_DEZENAS_APOSTA,
    max_dezenas: int = MAX_DEZENAS_APOSTA,
) -> pd.DataFrame:
    """
    Gera a tabela comparativa oficial para modalidades de min_dezenas a max_dezenas.
    Se orcamento for fornecido, inclui quantidade máxima de apostas possíveis,
    combinações totais, saldo restante, aproveitamento (%) e chance de Sena do bloco.
    """
    linhas: List[Dict[str, object]] = []
    for n in range(min_dezenas, max_dezenas + 1):
        info = probabilidades_modalidade(n, preco_simples=preco_simples)
        if orcamento is not None:
            qtd_possiveis = int(orcamento // info["custo"]) if info["custo"] > 0 else 0
            custo_total = round(qtd_possiveis * info["custo"], 2)
            saldo = round(orcamento - custo_total, 2)
            aproveitamento = (custo_total / orcamento * 100.0) if orcamento > 0 else 0.0
            comb_totais = qtd_possiveis * info["combinacoes_simples"]
            p_sena_bloco = min(1.0, comb_totais / TOTAL_COMBINACOES_SENA)
            info.update(
                {
                    "qtd_apostas_possiveis": qtd_possiveis,
                    "custo_total_bloco": custo_total,
                    "saldo_nao_utilizado": saldo,
                    "aproveitamento_pct": round(aproveitamento, 2),
                    "combinacoes_totais_bloco": comb_totais,
                    "p_sena_bloco": p_sena_bloco,
                    "chance_sena_bloco_1_em": (1.0 / p_sena_bloco) if p_sena_bloco > 0 else float("inf"),
                }
            )
        linhas.append(info)
    return pd.DataFrame(linhas)


def probabilidade_sena_combinacoes_unicas(n_combinacoes_unicas: int) -> Dict[str, float]:
    """
    Probabilidade EXATA de acertar a Sena para qualquer carteira com n_combinacoes_unicas
    sêxtuplos distintos (pois sêxtuplos distintos são eventos mutuamente exclusivos para a Sena!).
    """
    if n_combinacoes_unicas < 0:
        raise ValueError("n_combinacoes_unicas não pode ser negativo.")
    n_eff = min(n_combinacoes_unicas, TOTAL_COMBINACOES_SENA)
    p = n_eff / TOTAL_COMBINACOES_SENA
    return {
        "combinacoes_unicas": n_eff,
        "p_sena": p,
        "p_sena_pct": p * 100.0,
        "chance_1_em": (1.0 / p) if p > 0 else float("inf"),
        "multiplicador_vs_simples": float(n_eff),
    }


def valor_esperado_premios_carteira(n_combinacoes_totais: int) -> Dict[str, float]:
    """
    Retorna o valor esperado EXATO de combinações premiadas (Sena, Quina e Quadra)
    pela linearidade da expectativa. Nota: se houver combinações repetidas, o prêmio
    seria multiplicado nas repetições, mas a probabilidade de acertar ao menos uma Sena
    depende apenas de combinações únicas.
    """
    p6_1 = prob_exata_acertos(6, 6)
    p5_1 = prob_exata_acertos(6, 5)
    p4_1 = prob_exata_acertos(6, 4)
    return {
        "esperado_senas": n_combinacoes_totais * p6_1,
        "esperado_quinas": n_combinacoes_totais * p5_1,
        "esperado_quadras": n_combinacoes_totais * p4_1,
        "esperado_total_premios": n_combinacoes_totais * (p6_1 + p5_1 + p4_1),
    }
