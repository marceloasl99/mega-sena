"""Testes do modelo de popularidade (seleção consciente) e do índice de rateio."""

import math

import pytest

from modules.popularidade import (
    calibrar_referencia,
    estimar_modelo,
    features_combinacao,
    indice_popularidade,
    resumo_distribuicao,
)


def test_features_basicas():
    f = features_combinacao([1, 2, 3, 40, 50, 60])
    assert f["n_le31"] == 3
    assert f["n_le12"] == 3
    assert f["n_mult10"] == 3          # 40, 50, 60
    assert f["consec"] == 2            # (1,2) e (2,3)
    assert f["pares"] == 4             # 2, 40, 50, 60


def test_features_todas_acima_de_31():
    f = features_combinacao([32, 33, 44, 55, 57, 59])
    assert f["n_le31"] == 0
    assert f["n_le12"] == 0


def test_modelo_ajusta_e_coeficientes_tem_sinal_esperado():
    res = estimar_modelo()
    assert res["n_concursos"] > 1500
    coefs = {c["variavel"]: c for c in res["coeficientes"]}

    # Efeito aniversário: dezenas <= 31 aumentam a popularidade (mais ganhadores)
    assert coefs["n_le31"]["coeficiente"] > 0
    assert coefs["n_le31"]["t"] > 5
    assert coefs["n_le12"]["coeficiente"] > 0
    # Dezenas redondas e pares consecutivos: menos populares
    assert coefs["n_mult10"]["coeficiente"] < 0
    assert coefs["consec"]["coeficiente"] < 0
    # Ajuste modesto mas real (não é um modelo preditivo de sorteio)
    assert 0.05 < res["r2"] < 0.9
    # Estabilidade fora da amostra
    assert res["validacao_fora_da_amostra"]["correlacao_previsto_observado"] > 0.3


def test_indice_impopular_maior_que_popular():
    modelo = estimar_modelo()
    impopular = indice_popularidade([37, 41, 45, 49, 53, 59], modelo)
    popular = indice_popularidade([1, 2, 3, 4, 5, 6], modelo)
    assert impopular.indice_popularidade < popular.indice_popularidade
    assert impopular.multiplicador_valor_esperado > popular.multiplicador_valor_esperado
    # O modelo nunca promete vantagem absurda
    assert impopular.multiplicador_valor_esperado < 5.0


def test_indice_exige_seis_dezenas():
    with pytest.raises(ValueError):
        indice_popularidade([1, 2, 3, 4, 5])


def test_distribuicao_do_indice_centrada_em_um():
    resumo = resumo_distribuicao(n=20_000)
    assert 0.9 < resumo["mediana"] < 1.1
    assert resumo["min"] < 1.0 < resumo["max"]
    assert resumo["multiplicador_maximo_ev"] > 1.0


def test_multiplicador_e_inverso_do_indice():
    modelo = estimar_modelo()
    r = indice_popularidade([7, 13, 22, 31, 44, 58], modelo)
    assert math.isclose(r.indice_popularidade * r.multiplicador_valor_esperado, 1.0, rel_tol=1e-3)


def test_calibracao_referencia_e_estavel():
    ref1 = calibrar_referencia(n=20_000, seed=7)
    ref2 = calibrar_referencia(n=20_000, seed=7)
    assert ref1 == ref2
