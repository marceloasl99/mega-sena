"""
Módulo de simulação Monte Carlo vetorizada para carteiras da Mega-Sena.

Características técnicas:
- Suporta >= 100.000 sorteios uniformes exatos de 6 dezenas distintas em [1, 60];
- Calcula corretamente a multiplicidade exata de prêmios (Sena, Quina e Quadra)
  para apostas simples (6 dezenas) e múltiplas (7 a 20 dezenas);
- Distingue rigorosamente:
  * Probabilidade de acertar AO MENOS UM prêmio em cada faixa;
  * Quantidade média total de combinações premiadas por sorteio (valor esperado);
- Calcula intervalos de confiança de 95% (Wilson) e compara com fórmulas exatas;
- Alerta explicitamente contra dupla contagem se a carteira contiver sêxtuplos repetidos.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from modules.combinatoria import contar_combinacoes_carteira, normalizar_aposta
from modules.probabilidades import (
    UNIVERSO_DEZENAS,
    premios_multiplos_por_acerto,
    probabilidade_sena_combinacoes_unicas,
    valor_esperado_premios_carteira,
)


def _ic_wilson(sucessos: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    z = float(stats.norm.ppf(1.0 - alpha / 2.0))
    p = sucessos / n
    denom = 1.0 + z * z / n
    centro = (p + z * z / (2.0 * n)) / denom
    margem = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, centro - margem), min(1.0, centro + margem))


def sortear_concursos_uniformes(n_sorteios: int, seed: int = 42) -> np.ndarray:
    """
    Gera `n_sorteios` sorteios independentes e uniformes de 6 dezenas distintas em [0, 59].
    Retorna array shape (n_sorteios, 6) com dtype int8.
    """
    rng = np.random.default_rng(seed)
    out = np.empty((n_sorteios, 6), dtype=np.int8)
    preenchidos = 0
    while preenchidos < n_sorteios:
        falta = n_sorteios - preenchidos
        lote = int(falta * 1.35) + 64
        cand = rng.integers(0, UNIVERSO_DEZENAS, size=(lote, 6), dtype=np.int8)
        cand.sort(axis=1)
        validos = np.all(cand[:, 1:] > cand[:, :-1], axis=1)
        bons = cand[validos]
        pegar = min(falta, len(bons))
        out[preenchidos : preenchidos + pegar] = bons[:pegar]
        preenchidos += pegar
    return out


def simular_carteira(
    apostas: Sequence[Sequence[int]],
    n_sorteios: int = 100_000,
    seed: int = 42,
    sorteios_pregerados: np.ndarray | None = None,
) -> Dict[str, Any]:
    """
    Simula `n_sorteios` da Mega-Sena para uma carteira (de 6 a 20 dezenas por aposta).
    Usa álgebra matricial em blocos (chunked float32 GEMM) para alta performance e baixo consumo de RAM.
    """
    norm_apostas = [normalizar_aposta(a) for a in apostas]
    if not norm_apostas:
        raise ValueError("Carteira vazia não pode ser simulada.")

    comb_info = contar_combinacoes_carteira(norm_apostas)
    n_apostas = len(norm_apostas)
    tamanhos = [len(a) for a in norm_apostas]

    # Matriz indicadora das apostas (60 x n_apostas)
    mat_apostas = np.zeros((UNIVERSO_DEZENAS, n_apostas), dtype=np.float32)
    for j, ap in enumerate(norm_apostas):
        for d in ap:
            mat_apostas[d - 1, j] = 1.0

    # Tabelas de multiplicidade de prêmios por (aposta j, k acertos em 0..6)
    mult_sena = np.zeros((n_apostas, 7), dtype=np.int32)
    mult_quina = np.zeros((n_apostas, 7), dtype=np.int32)
    mult_quadra = np.zeros((n_apostas, 7), dtype=np.int32)
    for j, n_dez in enumerate(tamanhos):
        for k in range(4, 7):
            m = premios_multiplos_por_acerto(n_dez, k)
            mult_sena[j, k] = m["sena"]
            mult_quina[j, k] = m["quina"]
            mult_quadra[j, k] = m["quadra"]

    sorteios = (
        sorteios_pregerados
        if sorteios_pregerados is not None
        else sortear_concursos_uniformes(n_sorteios, seed=seed)
    )
    n_total = len(sorteios)

    # Acumuladores
    sorteios_com_sena = 0
    sorteios_com_quina = 0
    sorteios_com_quadra = 0
    sorteios_com_qualquer = 0

    total_senas = 0
    total_quinas = 0
    total_quadras = 0

    dist_max_acertos = np.zeros(7, dtype=np.int64)
    dist_premios_por_sorteio: Dict[int, int] = {}

    chunk = 25_000
    j_idx = np.arange(n_apostas)

    for inicio in range(0, n_total, chunk):
        fim = min(inicio + chunk, n_total)
        lote = sorteios[inicio:fim]
        m = len(lote)

        # Constrói matriz binária (m x 60) do lote de sorteios
        mat_s = np.zeros((m, UNIVERSO_DEZENAS), dtype=np.float32)
        rows = np.arange(m)[:, None]
        mat_s[rows, lote] = 1.0

        # Acertos por aposta: (m x n_apostas), inteiros em 0..6
        hits = np.rint(mat_s @ mat_apostas).astype(np.int8)

        # Máximo de acertos na carteira em cada sorteio
        max_h = hits.max(axis=1)
        bc = np.bincount(max_h, minlength=7)
        dist_max_acertos += bc[:7]

        # Mapeia (j, k) -> quantidade de prêmios em cada faixa
        s_mat = mult_sena[j_idx[None, :], hits]
        qi_mat = mult_quina[j_idx[None, :], hits]
        qd_mat = mult_quadra[j_idx[None, :], hits]

        s_tot = s_mat.sum(axis=1)
        qi_tot = qi_mat.sum(axis=1)
        qd_tot = qd_mat.sum(axis=1)
        any_tot = s_tot + qi_tot + qd_tot

        sorteios_com_sena += int(np.sum(s_tot > 0))
        sorteios_com_quina += int(np.sum(qi_tot > 0))
        sorteios_com_quadra += int(np.sum(qd_tot > 0))
        sorteios_com_qualquer += int(np.sum(any_tot > 0))

        total_senas += int(s_tot.sum())
        total_quinas += int(qi_tot.sum())
        total_quadras += int(qd_tot.sum())

        # Distribuição da contagem de combinações premiadas por sorteio
        vals, cnts = np.unique(any_tot, return_counts=True)
        for v, c in zip(vals, cnts):
            dist_premios_por_sorteio[int(v)] = dist_premios_por_sorteio.get(int(v), 0) + int(c)

    # Intervalos de confiança de 95% (Wilson)
    ic_sena = _ic_wilson(sorteios_com_sena, n_total)
    ic_quina = _ic_wilson(sorteios_com_quina, n_total)
    ic_quadra = _ic_wilson(sorteios_com_quadra, n_total)
    ic_qualquer = _ic_wilson(sorteios_com_qualquer, n_total)

    # Referências analíticas exatas
    sena_exata = probabilidade_sena_combinacoes_unicas(comb_info["combinacoes_unicas"])
    exp_exato = valor_esperado_premios_carteira(comb_info["combinacoes_compradas"])

    return {
        "n_sorteios": n_total,
        "seed": seed,
        "qtd_jogos": n_apostas,
        "combinacoes_compradas": comb_info["combinacoes_compradas"],
        "combinacoes_unicas": comb_info["combinacoes_unicas"],
        "combinacoes_repetidas": comb_info["combinacoes_repetidas"],
        "alerta_duplicidade": (
            f"Atenção: {comb_info['combinacoes_repetidas']} combinações repetidas detectadas."
            if comb_info["combinacoes_repetidas"] > 0
            else None
        ),
        # Probabilidades estimadas de AO MENOS UM prêmio no sorteio
        "prob_estimada_sena": sorteios_com_sena / n_total,
        "prob_exata_sena": sena_exata["p_sena"],
        "ic95_sena": ic_sena,
        "prob_estimada_quina": sorteios_com_quina / n_total,
        "ic95_quina": ic_quina,
        "prob_estimada_quadra": sorteios_com_quadra / n_total,
        "ic95_quadra": ic_quadra,
        "prob_estimada_qualquer_premio": sorteios_com_qualquer / n_total,
        "ic95_qualquer_premio": ic_qualquer,
        # Contagens absolutas e médias (incluindo múltiplos prêmios em apostas de 7-20 dezenas)
        "sorteios_com_sena": sorteios_com_sena,
        "sorteios_com_quina": sorteios_com_quina,
        "sorteios_com_quadra": sorteios_com_quadra,
        "sorteios_com_qualquer_premio": sorteios_com_qualquer,
        "total_senas_ganhas": total_senas,
        "total_quinas_ganhas": total_quinas,
        "total_quadras_ganhas": total_quadras,
        "media_quinas_por_sorteio_sim": total_quinas / n_total,
        "media_quinas_por_sorteio_exata": exp_exato["esperado_quinas"],
        "media_quadras_por_sorteio_sim": total_quadras / n_total,
        "media_quadras_por_sorteio_exata": exp_exato["esperado_quadras"],
        "media_combinacoes_premiadas_por_sorteio": (total_senas + total_quinas + total_quadras) / n_total,
        "distribuicao_max_acertos": {k: int(dist_max_acertos[k]) for k in range(7)},
        "distribuicao_premios_por_sorteio": dict(sorted(dist_premios_por_sorteio.items())),
    }


def simular_varias_carteiras(
    carteiras: Dict[str, Sequence[Sequence[int]]],
    n_sorteios: int = 100_000,
    seed: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, Dict[str, Any]]]:
    """
    Simula múltiplas carteiras contra o MESMO conjunto de `n_sorteios` (redução de variância
    por números aleatórios comuns — Common Random Numbers) para comparação justa.
    """
    sorteios = sortear_concursos_uniformes(n_sorteios, seed=seed)
    detalhes: Dict[str, Dict[str, Any]] = {}
    linhas: List[Dict[str, Any]] = []

    for nome, cart in carteiras.items():
        if not cart:
            continue
        res = simular_carteira(cart, n_sorteios=n_sorteios, seed=seed, sorteios_pregerados=sorteios)
        detalhes[nome] = res
        linhas.append(
            {
                "Carteira": nome,
                "Jogos": res["qtd_jogos"],
                "Comb. únicas": res["combinacoes_unicas"],
                "P(Sena) exata": res["prob_exata_sena"],
                "P(>=1 Quina) sim (%)": round(res["prob_estimada_quina"] * 100.0, 4),
                "IC95% Quina (%)": f"[{res['ic95_quina'][0]*100:.4f}, {res['ic95_quina'][1]*100:.4f}]",
                "P(>=1 Quadra) sim (%)": round(res["prob_estimada_quadra"] * 100.0, 4),
                "IC95% Quadra (%)": f"[{res['ic95_quadra'][0]*100:.4f}, {res['ic95_quadra'][1]*100:.4f}]",
                "P(>=1 Prêmio) sim (%)": round(res["prob_estimada_qualquer_premio"] * 100.0, 4),
                "Média Quadras/sorteio (sim)": round(res["media_quadras_por_sorteio_sim"], 5),
                "Média Quadras/sorteio (exata)": round(res["media_quadras_por_sorteio_exata"], 5),
                "Média comb. premiadas": round(res["media_combinacoes_premiadas_por_sorteio"], 5),
            }
        )

    return pd.DataFrame(linhas), detalhes
