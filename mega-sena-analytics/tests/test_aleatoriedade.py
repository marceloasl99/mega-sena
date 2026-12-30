"""Testes da base enriquecida e da bateria de aleatoriedade."""

import math

import numpy as np
import pandas as pd
import pytest

from modules.base_enriquecida import (
    carregar_base_completa,
    conferir_contra_base_tratada,
    preco_aposta_simples_em,
)
import modules.aleatoriedade as aleat

distribuicao_exata_soma = aleat.distribuicao_exata_soma
_espera = aleat.teste_espera_geometrica
_posicoes = aleat.teste_posicoes
_soma = aleat.teste_soma


# ---------------------------------------------------------------------------
# Base enriquecida
# ---------------------------------------------------------------------------
def test_base_completa_tem_todas_as_colunas_essenciais():
    d = carregar_base_completa()
    for col in (
        "concurso", "data", "d1", "d6",
        "ganhadores_sena", "ganhadores_quina", "ganhadores_quadra",
        "premio_quina", "premio_quadra", "arrecadacao",
    ):
        assert col in d.columns, col
    assert len(d) >= 3099
    assert d["concurso"].is_monotonic_increasing


def test_base_completa_bate_com_a_base_tratada():
    d = carregar_base_completa()
    conf = conferir_contra_base_tratada(d)
    assert conf["verificado"]
    assert conf["divergencias_dezenas"] == 0


def test_base_completa_sem_dezenas_invalidas():
    d = carregar_base_completa()
    dez = d[[f"d{i}" for i in range(1, 7)]].to_numpy()
    assert dez.min() >= 1 and dez.max() <= 60
    assert (np.diff(np.sort(dez, axis=1), axis=1) > 0).all()


def test_preco_oficial_por_era():
    from datetime import date

    assert preco_aposta_simples_em(date(2020, 1, 1)) == 4.50
    assert preco_aposta_simples_em(date(2025, 12, 1)) == 6.00
    assert preco_aposta_simples_em(date(2000, 1, 1)) == 1.00


# ---------------------------------------------------------------------------
# Distribuição exata da soma
# ---------------------------------------------------------------------------
def test_distribuicao_exata_da_soma():
    valores, probs = distribuicao_exata_soma()
    assert math.isclose(probs.sum(), 1.0, rel_tol=1e-9)
    media = float((valores * probs).sum())
    assert math.isclose(media, 183.0, abs_tol=1e-6)   # média teórica exata
    assert valores[probs.argmax()] > 140             # moda próxima do centro


# ---------------------------------------------------------------------------
# Testes estatísticos
# ---------------------------------------------------------------------------
def test_posicoes_sao_uniformes_em_historico_simulado():
    rng = np.random.default_rng(3)
    n = 1200
    cand = rng.integers(1, 61, size=(int(n * 1.4) + 32, 6))
    cand = cand[np.all(np.diff(np.sort(cand, axis=1), axis=1) > 0, axis=1)][:n]
    cols = {f"d{i}": cand[:, i - 1] for i in range(1, 7)}
    df = pd.DataFrame(cols)
    for i in range(1, 7):
        df[f"o{i}"] = df[f"d{i}"]     # histórico "justo": ordem = dezenas
    pos = _posicoes(df)
    assert len(pos) == 6
    assert pos["rejeita_5pct"].sum() <= 1        # no máximo um falso positivo


def test_espera_detecta_memoria_artificial():
    """Se as mesmas dezenas sempre saem, os intervalos colapsam e a estatística explode."""
    n = 400
    df = pd.DataFrame(np.tile(np.arange(1, 7), (n, 1)), columns=[f"d{i}" for i in range(1, 7)])
    r = _espera(df)
    assert r["media_observada"] == 1.0
    assert r["chi2"] > 100


def test_teste_soma_nao_rejeita_historico_justo():
    rng = np.random.default_rng(11)
    n = 900
    cand = rng.integers(1, 61, size=(int(n * 1.4) + 32, 6))
    cand = cand[np.all(np.diff(np.sort(cand, axis=1), axis=1) > 0, axis=1)][:n]
    df = pd.DataFrame(cand, columns=[f"d{i}" for i in range(1, 7)])
    r = _soma(df)
    assert 175 < r["media_observada"] < 191
