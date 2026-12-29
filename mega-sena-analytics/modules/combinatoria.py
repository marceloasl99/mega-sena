"""
Módulo de combinatória de carteiras da Mega-Sena.

Funções para:
- Validar apostas (6 a 20 dezenas distintas entre 1 e 60);
- Expandir apostas múltiplas em suas combinações internas de 6 dezenas;
- Contar combinações totais, únicas e repetidas (evitando dupla contagem);
- Medir cobertura de dezenas, pares e trincas;
- Medir sobreposição entre apostas.
"""

from __future__ import annotations

import itertools
import math
from typing import Dict, Iterable, List, Sequence, Set, Tuple
import numpy as np

from modules.probabilidades import (
    MAX_DEZENAS_APOSTA,
    MIN_DEZENAS_APOSTA,
    PRECO_APOSTA_SIMPLES_PADRAO,
    UNIVERSO_DEZENAS,
    combinacoes_simples,
    preco_aposta,
    probabilidade_sena_combinacoes_unicas,
    valor_esperado_premios_carteira,
)

Aposta = Tuple[int, ...]


def normalizar_aposta(dezenas: Iterable[int]) -> Aposta:
    """Valida e normaliza uma aposta como tupla ordenada de inteiros únicos entre 1 e 60."""
    nums = sorted(int(d) for d in dezenas)
    if len(nums) != len(set(nums)):
        raise ValueError(f"Aposta contém dezenas duplicadas: {nums}")
    if len(nums) < MIN_DEZENAS_APOSTA or len(nums) > MAX_DEZENAS_APOSTA:
        raise ValueError(
            f"Quantidade de dezenas inválida ({len(nums)}). Permitido: {MIN_DEZENAS_APOSTA} a {MAX_DEZENAS_APOSTA}."
        )
    if nums[0] < 1 or nums[-1] > UNIVERSO_DEZENAS:
        raise ValueError(f"Dezenas fora do intervalo 1..{UNIVERSO_DEZENAS}: {nums}")
    return tuple(nums)


def expandir_combinacoes_6(aposta: Sequence[int]) -> List[Tuple[int, int, int, int, int, int]]:
    """Expande uma aposta de n dezenas (6 <= n <= 20) em todas as suas C(n, 6) combinações simples."""
    norm = normalizar_aposta(aposta)
    return list(itertools.combinations(norm, 6))


def contar_combinacoes_carteira(
    apostas: Sequence[Sequence[int]],
    limite_expansao: int = 200_000,
) -> Dict[str, object]:
    """
    Analisa as combinações simples (sêxtuplos) de uma carteira de apostas.

    Distingue explicitamente:
    - qtd_jogos: número de volantes/apostas registradas;
    - combinacoes_compradas: soma de C(n_i, 6) de todas as apostas;
    - combinacoes_unicas: quantidade de sêxtuplos distintos (sem repetição);
    - combinacoes_repetidas: combinacoes_compradas - combinacoes_unicas.
    """
    norm_apostas = [normalizar_aposta(a) for a in apostas]
    total_compradas = sum(combinacoes_simples(len(a)) for a in norm_apostas)

    if total_compradas <= limite_expansao:
        unicas: Set[Tuple[int, ...]] = set()
        for a in norm_apostas:
            unicas.update(itertools.combinations(a, 6))
        n_unicas = len(unicas)
        exato = True
    else:
        # Para carteiras gigantes (ex.: apostas de 18-20 dezenas), estima via inclusão-exclusão par a par
        # quando não há duplicatas óbvias entre apostas
        sobrepos_par = 0
        for i in range(len(norm_apostas)):
            si = set(norm_apostas[i])
            for j in range(i + 1, len(norm_apostas)):
                inter = len(si.intersection(norm_apostas[j]))
                if inter >= 6:
                    sobrepos_par += math.comb(inter, 6)
        n_unicas = max(0, total_compradas - sobrepos_par)
        exato = sobrepos_par == 0

    return {
        "qtd_jogos": len(norm_apostas),
        "combinacoes_compradas": total_compradas,
        "combinacoes_unicas": n_unicas,
        "combinacoes_repetidas": total_compradas - n_unicas,
    }


def metricas_cobertura_carteira(
    apostas: Sequence[Sequence[int]],
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> Dict[str, object]:
    """
    Calcula as métricas completas de cobertura de uma carteira de apostas:
    custo total, combinações compradas/únicas/repetidas, cobertura de dezenas,
    pares e trincas, sobreposição média/máxima, dispersão de uso das dezenas,
    probabilidade exata de Sena e valores esperados de prêmios.
    """
    norm_apostas = [normalizar_aposta(a) for a in apostas]
    if not norm_apostas:
        return {
            "qtd_jogos": 0,
            "modalidades": [],
            "custo_total": 0.0,
            "combinacoes_compradas": 0,
            "combinacoes_unicas": 0,
            "combinacoes_repetidas": 0,
            "dezenas_cobertas": 0,
            "cobertura_dezenas_pct": 0.0,
            "min_uso_dezena": 0,
            "max_uso_dezena": 0,
            "desvio_uso_dezenas": 0.0,
            "pares_unicos": 0,
            "cobertura_pares_pct": 0.0,
            "cobertura_trincas_pct": 0.0,
            "sobreposicao_media": 0.0,
            "sobreposicao_maxima": 0,
            "desvio_uso_dezenas": 0.0,
            "p_sena": 0.0,
            "chance_sena_1_em": float("inf"),
        }

    comb_info = contar_combinacoes_carteira(norm_apostas)
    custo_total = round(sum(preco_aposta(len(a), preco_simples) for a in norm_apostas), 2)

    # Frequência de uso das 60 dezenas na carteira
    uso_dezenas = np.zeros(UNIVERSO_DEZENAS, dtype=int)
    pares_set: Set[Tuple[int, int]] = set()
    trincas_set: Set[Tuple[int, int, int]] = set()

    for a in norm_apostas:
        for d in a:
            uso_dezenas[d - 1] += 1
        for p in itertools.combinations(a, 2):
            pares_set.add(p)
        if len(a) <= 12:  # Evita explosão combinatória em apostas muito grandes
            for t in itertools.combinations(a, 3):
                trincas_set.add(t)

    dezenas_cobertas = int(np.sum(uso_dezenas > 0))
    total_pares_universo = math.comb(UNIVERSO_DEZENAS, 2)      # 1.770
    total_trincas_universo = math.comb(UNIVERSO_DEZENAS, 3)    # 34.220

    # Sobreposição par a par entre apostas (número de dezenas em comum)
    sets = [set(a) for a in norm_apostas]
    overlaps: List[int] = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            overlaps.append(len(sets[i].intersection(sets[j])))

    sobrep_media = float(np.mean(overlaps)) if overlaps else 0.0
    sobrep_max = int(np.max(overlaps)) if overlaps else 0

    sena_info = probabilidade_sena_combinacoes_unicas(comb_info["combinacoes_unicas"])
    exp_info = valor_esperado_premios_carteira(comb_info["combinacoes_compradas"])

    return {
        "qtd_jogos": comb_info["qtd_jogos"],
        "modalidades": sorted(set(len(a) for a in norm_apostas)),
        "custo_total": custo_total,
        "combinacoes_compradas": comb_info["combinacoes_compradas"],
        "combinacoes_unicas": comb_info["combinacoes_unicas"],
        "combinacoes_repetidas": comb_info["combinacoes_repetidas"],
        "dezenas_cobertas": dezenas_cobertas,
        "cobertura_dezenas_pct": round(dezenas_cobertas / UNIVERSO_DEZENAS * 100.0, 2),
        "min_uso_dezena": int(uso_dezenas.min()),
        "max_uso_dezena": int(uso_dezenas.max()),
        "desvio_uso_dezenas": round(float(uso_dezenas.std()), 3),
        "pares_unicos": len(pares_set),
        "cobertura_pares_pct": round(len(pares_set) / total_pares_universo * 100.0, 2),
        "trincas_unicas": len(trincas_set),
        "cobertura_trincas_pct": round(len(trincas_set) / total_trincas_universo * 100.0, 2),
        "sobreposicao_media": round(sobrep_media, 3),
        "sobreposicao_maxima": sobrep_max,
        "p_sena": sena_info["p_sena"],
        "chance_sena_1_em": sena_info["chance_1_em"],
        "esperado_quinas": exp_info["esperado_quinas"],
        "esperado_quadras": exp_info["esperado_quadras"],
    }


def matriz_sobreposicao(apostas: Sequence[Sequence[int]]) -> np.ndarray:
    """Retorna matriz simétrica n x n com o número de dezenas em comum entre cada par de apostas."""
    norm = [set(normalizar_aposta(a)) for a in apostas]
    n = len(norm)
    mat = np.zeros((n, n), dtype=int)
    for i in range(n):
        mat[i, i] = len(norm[i])
        for j in range(i + 1, n):
            ov = len(norm[i].intersection(norm[j]))
            mat[i, j] = ov
            mat[j, i] = ov
    return mat


def formatar_aposta(aposta: Sequence[int]) -> str:
    """Formata uma aposta como '01 - 12 - 23 - 34 - 45 - 56'."""
    norm = normalizar_aposta(aposta)
    return " - ".join(f"{d:02d}" for d in norm)
