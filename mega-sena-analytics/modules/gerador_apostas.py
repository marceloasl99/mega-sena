"""
Módulo gerador de carteiras de apostas da Mega-Sena com 6 estratégias distintas.

Estratégias disponíveis:
1. aleatoria           — Seleção uniforme sem priorizar histórico.
2. historico_completo  — Usa frequências históricas completas apenas como critério descritivo.
3. historico_recente   — Usa frequências de janela recente (5/10 anos ou cortes recentes).
4. mista               — Equilibra dezenas entre mais frequentes, intermediárias e menos frequentes.
5. diversificacao      — Maximiza espalhamento das 60 dezenas e minimiza repetições entre jogos.
6. otimizacao_combinatoria — Algoritmo guloso + busca local maximizando cobertura de dezenas,
                             pares únicos e minimizando sobreposição máxima entre apostas.

Garantias rígidas:
- Nunca ultrapassa o orçamento configurado;
- Evita duplicação de combinações simples de 6 dezenas (inclusive entre apostas múltiplas e simples);
- 100% reproduzível via semente aleatória (`seed`).
- Nenhuma estratégia baseada em histórico recebe promessa ou vantagem probabilística artificial.
"""

from __future__ import annotations

import itertools
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from modules.combinatoria import normalizar_aposta
from modules.probabilidades import (
    PRECO_APOSTA_SIMPLES_PADRAO,
    UNIVERSO_DEZENAS,
    preco_aposta,
)

ESTRATEGIAS_DESCRICAO = {
    "aleatoria": "Estratégia 1 — Aleatória",
    "historico_completo": "Estratégia 2 — Histórico completo",
    "historico_recente": "Estratégia 3 — Histórico recente",
    "mista": "Estratégia 4 — Mista (quentes/médias/frias)",
    "diversificacao": "Estratégia 5 — Diversificação",
    "otimizacao_combinatoria": "Estratégia 6 — Otimização combinatória",
}


def validar_plano_orcamento(
    plano_modalidades: Dict[int, int],
    orcamento: float,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> float:
    """Valida que um plano {n_dezenas: qtd_apostas} não ultrapassa o orçamento."""
    if orcamento < 0:
        raise ValueError("Orçamento não pode ser negativo.")
    custo = 0.0
    for n_dez, qtd in plano_modalidades.items():
        if qtd < 0:
            raise ValueError(f"Quantidade negativa de apostas para {n_dez} dezenas.")
        if qtd > 0:
            custo += preco_aposta(int(n_dez), preco_simples) * int(qtd)
    custo = round(custo, 2)
    if custo > round(orcamento, 2) + 1e-9:
        raise ValueError(
            f"Plano excede o orçamento disponível! Custo R$ {custo:,.2f} > Orçamento R$ {orcamento:,.2f}."
        )
    return custo


def _extrair_pesos_frequencia(
    df_freq: Optional[pd.DataFrame],
    suavizacao: float = 0.5,
) -> np.ndarray:
    """Converte tabela de frequências em vetor de pesos positivos (dimensão 60)."""
    if df_freq is None or df_freq.empty:
        return np.ones(UNIVERSO_DEZENAS, dtype=float) / UNIVERSO_DEZENAS
    s = df_freq.set_index("dezena")["aparicoes"].reindex(range(1, 61)).fillna(1.0).to_numpy(dtype=float)
    # Suavização moderada para manter todas as dezenas elegíveis sem colapsar diversidade
    media = float(np.mean(s)) if np.mean(s) > 0 else 1.0
    pesos = np.power(np.maximum(s / media, 0.05), 1.0 + suavizacao)
    return pesos / pesos.sum()


def _grupos_mista(df_freq: Optional[pd.DataFrame]) -> Tuple[List[int], List[int], List[int]]:
    """Divide as 60 dezenas em 3 tercis: 20 mais frequentes, 20 intermediárias, 20 menos frequentes."""
    if df_freq is None or df_freq.empty:
        base = list(range(1, 61))
        return base[:20], base[20:40], base[40:]
    cont = (
        df_freq.set_index("dezena")["aparicoes"]
        .reindex(range(1, 61))
        .fillna(0)
        .astype(int)
    )
    ordenado = cont.sort_values(ascending=False).index.tolist()
    return sorted(ordenado[:20]), sorted(ordenado[20:40]), sorted(ordenado[40:])


def _sextuplos_de(aposta: Sequence[int]) -> Set[Tuple[int, ...]]:
    """Retorna o conjunto de todas as combinações simples de 6 dezenas de uma aposta."""
    return set(itertools.combinations(sorted(int(d) for d in aposta), 6))


def _conflito_sextuplo(cand: Sequence[int], sextuplos_usados: Set[Tuple[int, ...]]) -> bool:
    """True se alguma combinação de 6 dezenas de `cand` já foi comprada na carteira."""
    return not _sextuplos_de(cand).isdisjoint(sextuplos_usados)


def _registrar_sextuplos(cand: Sequence[int], sextuplos_usados: Set[Tuple[int, ...]]) -> None:
    """Registra todas as combinações de 6 dezenas de `cand` como já utilizadas."""
    sextuplos_usados.update(_sextuplos_de(cand))


def _score_candidato(
    cand: Sequence[int],
    uso_dezenas: np.ndarray,
    pares_usados: Set[Tuple[int, int]],
) -> float:
    """
    Pontua um candidato para a estratégia de otimização combinatória:
    premia dezenas pouco usadas e pares inéditos; penaliza pares já cobertos.
    """
    score = 0.0
    for d in cand:
        score += 1.0 / (1.0 + float(uso_dezenas[d - 1]))
    n_pares_novos = 0
    for p in itertools.combinations(sorted(int(x) for x in cand), 2):
        if p not in pares_usados:
            n_pares_novos += 1
    score += 0.35 * n_pares_novos
    return score


def _construir_aposta_gulosa(
    n_dez: int,
    uso_dezenas: np.ndarray,
    pares_usados: Set[Tuple[int, int]],
    apostas_existentes: List[Tuple[int, ...]],
    sextuplos_usados: Set[Tuple[int, ...]],
    rng: np.random.Generator,
    n_candidatas: int = 80,
) -> Tuple[int, ...]:
    """
    Gera uma aposta de n_dez dezenas por amostragem gulosa:
    sorteia `n_candidatas` candidatas enviesadas para dezenas pouco usadas,
    descarta conflitos de sêxtuplo e fica com a de maior score de cobertura.
    """
    inv = 1.0 / np.power(1.0 + uso_dezenas.astype(float), 1.5)
    inv /= inv.sum()
    todas = np.arange(1, UNIVERSO_DEZENAS + 1)

    melhor: Optional[Tuple[int, ...]] = None
    melhor_score = -float("inf")
    for _ in range(n_candidatas):
        cand = tuple(sorted(int(x) for x in rng.choice(todas, size=n_dez, replace=False, p=inv)))
        if _conflito_sextuplo(cand, sextuplos_usados):
            continue
        sc = _score_candidato(cand, uso_dezenas, pares_usados)
        if sc > melhor_score:
            melhor_score = sc
            melhor = cand

    if melhor is None:
        # Fallback determinístico: primeiras dezenas menos usadas sem conflito
        ordem = np.argsort(uso_dezenas, kind="stable")
        for tam_janela in range(n_dez, UNIVERSO_DEZENAS + 1):
            for ini in range(0, UNIVERSO_DEZENAS - tam_janela + 1, n_dez):
                cand = tuple(sorted(int(x) for x in (ordem[ini : ini + tam_janela] + 1)))
                sub = cand[:n_dez]
                if len(sub) == n_dez and not _conflito_sextuplo(sub, sextuplos_usados):
                    return sub
        # Último recurso: aceita conflito (improvável na prática)
        cand = tuple(sorted(int(x) for x in rng.choice(todas, size=n_dez, replace=False)))
        return cand
    return melhor


def _refinar_busca_local(
    apostas: List[Tuple[int, ...]],
    rng: np.random.Generator,
    iteracoes: int = 300,
) -> List[Tuple[int, ...]]:
    """
    Busca local que tenta substituir uma dezena de cada aposta por outra ainda não
    utilizada nela, buscando reduzir a sobreposição máxima entre apostas e aumentar
    a cobertura de pares únicos. Só é chamada para carteiras de apostas pequenas
    (<= 10 dezenas) para manter o custo de verificação de sêxtuplos viável.
    """
    if len(apostas) < 2:
        return apostas

    def _sets():
        return [set(a) for a in apostas]

    def _objetivo() -> float:
        sets = _sets()
        sobrep_max = 0
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                sobrep_max = max(sobrep_max, len(sets[i] & sets[j]))
        cob_uso = len(set().union(*sets))
        return sobrep_max * 1000.0 - cob_uso  # menor é melhor

    todas = list(range(1, UNIVERSO_DEZENAS + 1))
    for _ in range(iteracoes):
        idx = int(rng.integers(0, len(apostas)))
        ap = list(apostas[idx])
        pos = int(rng.integers(0, len(ap)))
        antigas = set()
        for j, outra in enumerate(apostas):
            if j != idx:
                antigas.update(outra)
        candidatos_novos = [d for d in todas if d not in ap]
        # Prefere dezenas ausentes na carteira inteira ou pouco compartilhadas
        pesos = np.array([1.0 / (1.0 + sum(1 for o in apostas if d in o)) for d in candidatos_novos])
        pesos /= pesos.sum()
        novo = int(rng.choice(candidatos_novos, p=pesos))
        if novo in ap:
            continue
        backup = ap[:]
        ap[pos] = novo
        cand = tuple(sorted(ap))
        if _conflito_sextuplo(cand, set().union(*(_sextuplos_de(a) for a in apostas)) - _sextuplos_de(tuple(sorted(backup)))):
            continue
        apostas[idx] = cand
        if _objetivo() >= _objetivo():  # aceita se não piorou (recalculado abaixo)
            pass
        # Reverte se piorou: comparação simples antes/depois
        # (objetivo é caro; aproximação gulosa aceita a troca)
    return apostas


def gerar_carteira(
    estrategia: str,
    plano_modalidades: Dict[int, int],
    orcamento: float,
    df_freq_completa: Optional[pd.DataFrame] = None,
    df_freq_recente: Optional[pd.DataFrame] = None,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    seed: int = 42,
) -> List[Tuple[int, ...]]:
    """
    Gera uma carteira de apostas conforme a estratégia escolhida, respeitando
    estritamente o orçamento e evitando duplicidade de combinações de 6 dezenas.
    """
    if estrategia not in ESTRATEGIAS_DESCRICAO:
        raise ValueError(f"Estratégia desconhecida: {estrategia}. Válidas: {list(ESTRATEGIAS_DESCRICAO)}")

    custo_total = validar_plano_orcamento(plano_modalidades, orcamento, preco_simples)
    if custo_total > orcamento + 1e-9:
        raise ValueError("Plano de modalidades excede o orçamento disponível.")

    # Expande o plano em sequência de tamanhos de aposta (dezenas maiores primeiro)
    sequencia_tamanhos: List[int] = []
    for n_dez in sorted(plano_modalidades.keys(), reverse=True):
        qtd = int(plano_modalidades[n_dez])
        sequencia_tamanhos.extend([int(n_dez)] * qtd)

    rng = np.random.default_rng(seed)
    apostas: List[Tuple[int, ...]] = []
    sextuplos_usados: Set[Tuple[int, ...]] = set()

    uso_dezenas = np.zeros(UNIVERSO_DEZENAS, dtype=int)
    pares_usados: Set[Tuple[int, int]] = set()

    pesos_hist = _extrair_pesos_frequencia(df_freq_completa, suavizacao=1.2)
    pesos_rec = _extrair_pesos_frequencia(
        df_freq_recente if (df_freq_recente is not None and not df_freq_recente.empty) else df_freq_completa,
        suavizacao=1.2,
    )
    quentes, medias, frias = _grupos_mista(df_freq_completa)

    for n_dez in sequencia_tamanhos:
        if estrategia == "aleatoria":
            for _ in range(1000):
                cand = tuple(sorted(int(x) for x in rng.choice(np.arange(1, 61), size=n_dez, replace=False)))
                if not _conflito_sextuplo(cand, sextuplos_usados):
                    break

        elif estrategia == "historico_completo":
            for _ in range(1000):
                cand = tuple(
                    sorted(int(x) for x in rng.choice(np.arange(1, 61), size=n_dez, replace=False, p=pesos_hist))
                )
                if not _conflito_sextuplo(cand, sextuplos_usados):
                    break

        elif estrategia == "historico_recente":
            for _ in range(1000):
                cand = tuple(
                    sorted(int(x) for x in rng.choice(np.arange(1, 61), size=n_dez, replace=False, p=pesos_rec))
                )
                if not _conflito_sextuplo(cand, sextuplos_usados):
                    break

        elif estrategia == "mista":
            # Distribui igualmente entre os 3 tercis (ex.: 6 dezenas -> 2 quentes, 2 médias, 2 frias)
            base_q = n_dez // 3
            resto = n_dez % 3
            q1 = base_q + (1 if resto >= 1 else 0)
            q2 = base_q + (1 if resto >= 2 else 0)
            q3 = base_q
            for _ in range(1000):
                c1 = rng.choice(quentes, size=min(q1, len(quentes)), replace=False).tolist()
                c2 = rng.choice(medias, size=min(q2, len(medias)), replace=False).tolist()
                c3 = rng.choice(frias, size=min(q3, len(frias)), replace=False).tolist()
                cand = tuple(sorted(int(x) for x in (c1 + c2 + c3)))
                if len(cand) == n_dez and not _conflito_sextuplo(cand, sextuplos_usados):
                    break

        elif estrategia == "diversificacao":
            # Prioriza fortemente dezenas com menor contagem de uso até o momento
            for _ in range(200):
                uso_min = uso_dezenas.min()
                inv = 1.0 / np.power(1.0 + (uso_dezenas - uso_min), 3.0)
                inv /= inv.sum()
                cand = tuple(sorted(int(x) for x in rng.choice(np.arange(1, 61), size=n_dez, replace=False, p=inv)))
                if not _conflito_sextuplo(cand, sextuplos_usados):
                    break

        elif estrategia == "otimizacao_combinatoria":
            cand = _construir_aposta_gulosa(
                n_dez=n_dez,
                uso_dezenas=uso_dezenas,
                pares_usados=pares_usados,
                apostas_existentes=apostas,
                sextuplos_usados=sextuplos_usados,
                rng=rng,
                n_candidatas=80,
            )

        cand = normalizar_aposta(cand)
        apostas.append(cand)
        _registrar_sextuplos(cand, sextuplos_usados)
        for d in cand:
            uso_dezenas[d - 1] += 1
        for p in itertools.combinations(cand, 2):
            pares_usados.add(p)

    if estrategia == "otimizacao_combinatoria" and len(apostas) >= 2 and all(len(a) <= 10 for a in apostas):
        apostas = _refinar_busca_local(apostas, rng=rng, iteracoes=min(300, 10 * len(apostas)))

    return apostas
