"""
RODAS MATEMÁTICAS (covering designs / lotto designs) com garantia verificada.

O que é
-------
Uma "roda" é um conjunto de b apostas de 6 dezenas construídas sobre um pool de v
dezenas escolhidas, com uma promessa do tipo:

    "se as 6 dezenas sorteadas estiverem entre as suas v, então ao menos um dos
     seus jogos terá 4 acertos — garantido."

Formalmente é um *lotto design* L(v, k=6, m=6, t=4): um conjunto B de blocos de 6
dezenas em [v] tal que todo subconjunto de m dezenas intersecta algum bloco em pelo
menos t dezenas (Bate & van Rees, JCMCC 28, 1998). O caso m = t é a clássica
"covering design" C(v,6,t) (La Jolla Covering Repository).

O que uma roda faz e o que NÃO faz
----------------------------------
* NÃO aumenta a probabilidade de acerto: o valor esperado de cada bloco é idêntico
  ao de uma aposta avulsa. b blocos = b apostas simples; o custo é o mesmo.
* O QUE ELA FAZ: transfere a sorte da "sobrevivência" para a estrutura. Se o pool
  for atingido, o prêmio mínimo é garantido; a variância dos resultados cai.
* A pegadinha (que quase nenhum site de loteria conta): a garantia só é acionada
  quando as 6 dezenas sorteadas caem dentro do seu pool, o que ocorre com
  probabilidade C(v,6)/C(60,6) — cerca de 0,01% para v=15.

Aqui as garantias são VERIFICADAS por força bruta sobre todos os C(v,m) cenários, e
a probabilidade incondicional de prêmio é medida por Monte Carlo.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from modules.probabilidades import P_QUADRA_SIMPLES, TOTAL_COMBINACOES_SENA

RAIZ_CACHE: Dict[Tuple[int, int, int], np.ndarray] = {}

# ---------------------------------------------------------------------------
# Utilidades de máscaras de bits
# ---------------------------------------------------------------------------
_POPCOUNT_LUT = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def _popcount(arr: np.ndarray) -> np.ndarray:
    """Contagem de bits para arrays uint64 (vetorizado, sem laços Python)."""
    bytes_view = np.ascontiguousarray(arr, dtype="<u8").view(np.uint8).reshape(-1, 8)
    return _POPCOUNT_LUT[bytes_view].sum(axis=1, dtype=np.uint8)


def _mascara(dezenas: Iterable[int]) -> int:
    m = 0
    for d in dezenas:
        m |= 1 << (int(d) - 1)
    return m


def mascaras_combinacoes(v: int, k: int) -> np.ndarray:
    """Todas as máscaras de bits dos k-subconjuntos de {1..v}."""
    chave = (v, k, 0)
    if chave in RAIZ_CACHE:
        return RAIZ_CACHE[chave]
    mascaras = np.fromiter(
        (_mascara(c) for c in itertools.combinations(range(1, v + 1), k)),
        dtype=np.uint64,
        count=math.comb(v, k),
    )
    RAIZ_CACHE[chave] = mascaras
    return mascaras


def decompor_mascara(m: int) -> Tuple[int, ...]:
    """Converte máscara de bits de volta em tupla ordenada de dezenas."""
    return tuple(i + 1 for i in range(60) if (m >> i) & 1)


# ---------------------------------------------------------------------------
# Limite inferior de Schönheim
# ---------------------------------------------------------------------------
def limite_contagem(v: int, k: int, m: int, t: int) -> int:
    """
    Limite inferior elementar para lotto designs L(v,k,m,t) (m >= t).

    Cada bloco de k dezenas cobre no máximo sum_{i>=t} C(k,i)*C(v-k,m-i) cenários
    de m dezenas; logo b >= C(v,m) / (esse máximo). É válido para qualquer m >= t.
    """
    por_bloco = sum(
        math.comb(k, i) * math.comb(v - k, m - i)
        for i in range(t, min(k, m) + 1)
        if m - i >= 0
    )
    if por_bloco <= 0:
        return 0
    return math.ceil(math.comb(v, m) / por_bloco)


def limite_schonheim(v: int, k: int, t: int) -> int:
    """
    Limite inferior de Schönheim para o número de blocos de uma covering design
    C(v, k, t):

        L(v,k,t) >= ceil( v/k * L(v-1, k-1, t-1) ),  L(v,k,1) = ceil(v/k).

    É o melhor limite inferior genérico conhecido; serve para medir o quão longe
    uma roda heurística está do ótimo teórico.
    """
    if t <= 0:
        return 1
    if t == 1:
        return math.ceil(v / k)
    if t > k:
        raise ValueError("t não pode ser maior que k.")
    return math.ceil(v / k * limite_schonheim(v - 1, k - 1, t - 1))


# ---------------------------------------------------------------------------
# Construção da roda (lazy greedy + limpeza)
# ---------------------------------------------------------------------------
@dataclass
class Roda:
    """Roda (lotto design) construída e verificada."""

    v: int                       # tamanho do pool
    t: int                       # acertos garantidos
    m: int                       # dezenas sorteadas dentro do pool que disparam a garantia
    dezenas_pool: Tuple[int, ...]
    blocos: List[Tuple[int, ...]]
    garantia_verificada: bool
    cenarios_testados: int
    cenarios_nao_cobertos: int
    custo_por_jogo: float = 6.0
    meta: Dict[str, Any] = field(default_factory=dict)

    @property
    def n_blocos(self) -> int:
        return len(self.blocos)

    @property
    def custo_total(self) -> float:
        return round(self.n_blocos * self.custo_por_jogo, 2)

    @property
    def p_pool_atingido(self) -> float:
        """P(as 6 dezenas sorteadas caírem todas dentro do pool de v)."""
        return math.comb(self.v, 6) / TOTAL_COMBINACOES_SENA if self.v >= 6 else 0.0

    def as_dict(self) -> Dict[str, Any]:
        return {
            "v": self.v,
            "t": self.t,
            "m": self.m,
            "dezenas_pool": list(self.dezenas_pool),
            "n_jogos": self.n_blocos,
            "custo_total": self.custo_total,
            "garantia_verificada": self.garantia_verificada,
            "cenarios_testados": self.cenarios_testados,
            "cenarios_nao_cobertos": self.cenarios_nao_cobertos,
            "p_pool_atingido": round(self.p_pool_atingido, 8),
        }


def construir_roda(
    dezenas_pool: Sequence[int],
    t: int = 4,
    m: int = 6,
    k: int = 6,
    custo_por_jogo: float = 6.0,
    maximizar: int = 2000,
) -> Roda:
    """
    Constrói uma roda L(v, k, m, t) com busca gulosa preguiçosa (lazy greedy) e
    etapa de limpeza, e VERIFICA a garantia por enumeração exaustiva dos C(v,m)
    cenários possíveis.

    Garantia: se m dentre as 6 dezenas sorteadas estiverem dentro do pool, então ao
    menos um bloco terá >= t acertos.
    """
    pool = tuple(sorted(int(d) for d in dezenas_pool))
    v = len(pool)
    if v < k:
        raise ValueError("O pool precisa ter ao menos 6 dezenas.")
    if not (1 <= t <= k):
        raise ValueError("t deve estar entre 1 e 6.")

    # Trabalhamos em coordenadas 1..v (o pool é renumerado)
    universo = mascaras_combinacoes(v, m)          # cenários (m-subconjuntos)
    candidatos = mascaras_combinacoes(v, k)        # jogos possíveis
    if len(candidatos) > maximizar:
        # Para pools grandes limitamos o conjunto de candidatos: mantemos os
        # primeiros + amostra determinística (mantém a verificação exata da garantia).
        rng = np.random.default_rng(0)
        idx = rng.choice(len(candidatos), size=maximizar, replace=False)
        candidatos = np.sort(candidatos[idx])

    nao_coberto = np.ones(len(universo), dtype=bool)
    escolhidos: List[int] = []

    def cobertura(mascara: int, alvo: np.ndarray) -> int:
        inter = _popcount(universo[alvo] & np.uint64(mascara))
        return int(np.sum(inter >= t))

    # Lazy greedy: heap com limites superiores (a função de cobertura é submodular)
    import heapq

    heap: List[Tuple[int, int]] = []
    for i, c in enumerate(candidatos):
        c = int(c)
        heap.append((-cobertura(c, nao_coberto), i))
    heapq.heapify(heap)

    while heap and int(nao_coberto.sum()) > 0 and len(escolhidos) < maximizar:
        _bound, i = heapq.heappop(heap)
        c = int(candidatos[i])
        atual = cobertura(c, nao_coberto)
        if atual == 0:
            continue  # cobertura é monotonicamente decrescente: descarte definitivo
        if heap and -heap[0][0] > atual:
            heapq.heappush(heap, (-atual, i))
            continue
        escolhidos.append(c)
        inter = _popcount(universo & np.uint64(c))
        nao_coberto &= inter < t

    # Limpeza: remove blocos redundantes (do último para o primeiro)
    if escolhidos:
        restantes = escolhidos[:]
        for cand in list(escolhidos):
            teste = [b for b in restantes if b != cand]
            if not teste:
                continue
            cob = np.zeros(len(universo), dtype=bool)
            for b in teste:
                cob |= _popcount(universo & np.uint64(b)) >= t
            if cob.all():
                restantes = teste
        escolhidos = restantes

    blocos = [tuple(pool[i - 1] for i in decompor_mascara(int(c))) for c in escolhidos]
    blocos.sort()

    # --- verificação exaustiva da garantia ---------------------------------
    cenarios_ok = 0
    for cenario in universo:
        c = int(cenario)
        if any(_popcount(np.array([cenario & np.uint64(_mascara_local(b, pool))], dtype=np.uint64))[0] >= t for b in blocos):
            cenarios_ok += 1
    total = len(universo)

    return Roda(
        v=v,
        t=t,
        m=m,
        dezenas_pool=pool,
        blocos=blocos,
        garantia_verificada=(cenarios_ok == total),
        cenarios_testados=total,
        cenarios_nao_cobertos=total - cenarios_ok,
        custo_por_jogo=custo_por_jogo,
        meta={
            "limite_inferior": (
                limite_schonheim(v, k, t) if m == t else limite_contagem(v, k, m, t)
            ),
            "limite_schonheim_covering": limite_schonheim(v, k, t) if t <= k else None,
            "p_pool_atingido": round(math.comb(v, 6) / TOTAL_COMBINACOES_SENA, 8) if v >= 6 else 0.0,
            "candidatos_avaliados": int(len(candidatos)),
        },
    )


def _mascara_local(bloco: Sequence[int], pool: Sequence[int]) -> int:
    """Máscara do bloco em coordenadas locais do pool (1..v)."""
    mapa = {d: i + 1 for i, d in enumerate(pool)}
    return _mascara(mapa[d] for d in bloco)


# ---------------------------------------------------------------------------
# Probabilidade incondicional (Monte Carlo) — a parte que os sites escondem
# ---------------------------------------------------------------------------
def probabilidade_por_monte_carlo(
    blocos: Sequence[Sequence[int]],
    n_simulacoes: int = 400_000,
    seed: int = 42,
    lote: int = 100_000,
) -> Dict[str, float]:
    """
    Mede, por simulação de sorteios uniformes, a probabilidade de cada faixa de
    prêmio para uma carteira de apostas (e compara com apostas aleatórias de mesmo
    custo). É a única medida honesta de "quanto vale a roda".
    """
    if not blocos:
        return {}
    blocos_m = np.array([_mascara(sorted(int(d) for d in b)) for b in blocos], dtype=np.uint64)
    rng = np.random.default_rng(seed)
    contagem = {4: 0, 5: 0, 6: 0}
    feitos = 0
    while feitos < n_simulacoes:
        k = min(lote, n_simulacoes - feitos)
        # sorteios uniformes de 6 dezenas distintas em 1..60
        cand = rng.integers(1, 61, size=(int(k * 1.4) + 32, 6), dtype=np.int8)
        cand.sort(axis=1)
        cand = cand[np.all(cand[:, 1:] > cand[:, :-1], axis=1)][:k]
        if len(cand) < k:
            continue
        draws = np.bitwise_or.reduce(
            np.left_shift(np.uint64(1), (cand.astype(np.uint64) - np.uint64(1))), axis=1
        ).astype(np.uint64)
        melhor = np.zeros(len(draws), dtype=np.uint8)
        for b in blocos_m:
            acertos = _popcount(draws & b)
            melhor = np.maximum(melhor, acertos)
        for nota in (4, 5, 6):
            contagem[nota] = contagem.get(nota, 0) + int(np.sum(melhor == nota))
        feitos += len(cand)
    n = n_simulacoes
    p_quadra_ou_mais = (contagem[4] + contagem[5] + contagem[6]) / n
    return {
        "n_simulacoes": n,
        "p_quadra_ou_mais": p_quadra_ou_mais,
        "p_quadra_exata": contagem[4] / n,
        "p_quina": contagem[5] / n,
        "p_sena": contagem[6] / n,
        "n_jogos_avaliados": len(blocos),
    }


# ---------------------------------------------------------------------------
# Tabela comparativa de rodas
# ---------------------------------------------------------------------------
def tabela_rodas(vs: Sequence[int] = (9, 10, 11, 12, 13, 14, 15), t: int = 4, m: int = 6) -> "pd.DataFrame":
    """Constrói rodas para vários tamanhos de pool e resume custo x garantia."""
    import pandas as pd

    linhas = []
    for v in vs:
        pool = list(range(1, v + 1))
        roda = construir_roda(pool, t=t, m=m)
        linhas.append(
            {
                "pool_v": v,
                "garantia": f"{t} se {m}",
                "n_jogos": roda.n_blocos,
                "custo_reais": roda.custo_total,
                "limite_inferior": roda.meta.get("limite_inferior"),
                "garantia_verificada": roda.garantia_verificada,
                "cenarios_testados": roda.cenarios_testados,
                "p_pool_atingido_pct": round(roda.p_pool_atingido * 100, 6),
                "p_quadra_ou_mais_pct_teorica": round(
                    roda.n_blocos * P_QUADRA_SIMPLES * 100, 4
                ),
            }
        )
    return pd.DataFrame(linhas)


def explicar_roda() -> List[str]:
    """Texto honesto para exibir junto de qualquer roda gerada."""
    return [
        "A roda NÃO aumenta a chance de acerto: cada bloco continua com 1 em 50.063.860 para a sena.",
        "O que ela faz é garantir um prêmio mínimo SE o sorteio cair dentro do seu pool de dezenas.",
        "A probabilidade de o pool ser atingido é pequena: com 15 dezenas, C(15,6)/C(60,6) = 0,01%.",
        "Por isso, o ganho real da roda é reduzir a variância dos resultados, não o valor esperado.",
        "Nunca pague por uma 'roda mágica': gere a sua aqui, de graça, e confira a garantia.",
    ]
