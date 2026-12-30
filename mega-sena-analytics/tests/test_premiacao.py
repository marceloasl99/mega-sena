"""Testes das regras de premiação, do valor esperado e das rodas com garantia."""

import math

import pytest

from modules.base_enriquecida import P_QUADRA, P_QUINA, P_SENA
from modules.premiacao import (
    REGRA_ATUAL,
    fator_rateio_esperado,
    pools_por_regra,
    retorno_empirico_global,
    tabela_paciencia,
    tempo_ate_primeiro_acerto,
    valor_esperado_aposta,
)


# ---------------------------------------------------------------------------
# Probabilidades x tabela oficial da CAIXA
# ---------------------------------------------------------------------------
def test_probabilidades_conferem_com_tabela_oficial():
    # Tabela oficial (aposta simples de 6 dezenas): 1 em 50.063.860 | 154.518 | 2.332
    assert round(1 / P_SENA) == 50063860
    assert round(1 / P_QUINA) == 154518
    assert round(1 / P_QUADRA) == 2332


def test_soma_das_probabilidades_de_premio():
    p_any = P_SENA + P_QUINA + P_QUADRA
    assert math.isclose(p_any, 1 / 2298, rel_tol=0.01)  # "qualquer prêmio" oficial


# ---------------------------------------------------------------------------
# Regras de repartição
# ---------------------------------------------------------------------------
def test_regra_atual_fecha_em_100_por_cento():
    assert math.isclose(REGRA_ATUAL.total_pct, 100.0, abs_tol=1e-9)
    assert math.isclose(REGRA_ATUAL.premio_bruto_pct, 43.79, abs_tol=1e-9)


def test_pools_por_regra_somam_o_premio_bruto():
    p = pools_por_regra(1_000_000.0)
    soma = p["pool_sena"] + p["pool_quina"] + p["pool_quadra"] + p["acumulacao_0_5"] + p["reserva_virada"]
    assert math.isclose(soma, p["premio_bruto"], rel_tol=1e-9)
    assert p["pool_sena"] > p["pool_quadra"] > p["pool_quina"]


def test_retorno_empirico_e_menor_que_um():
    r = retorno_empirico_global()
    assert 0.25 < r["retorno_sobre_arrecadacao"] < 0.40
    assert r["perda_por_real_apostado"] > 0.6


# ---------------------------------------------------------------------------
# Rateio
# ---------------------------------------------------------------------------
def test_fator_rateio_degrada_com_muitos_acertadores():
    assert math.isclose(fator_rateio_esperado(0.0), 1.0, abs_tol=1e-9)
    assert fator_rateio_esperado(1.0) > fator_rateio_esperado(10.0)
    assert fator_rateio_esperado(1000.0) < 0.01


def test_valor_esperado_nunca_e_positivo():
    """Nenhuma configuração realista torna a aposta positiva."""
    for pool_sena in (10_000_000.0, 200_000_000.0, 1_000_000_000.0):
        ev = valor_esperado_aposta(
            pool_sena=pool_sena,
            pool_quina=pool_sena * 0.3,
            pool_quadra=pool_sena * 0.35,
            bilhetes_em_circulacao=500_000_000.0,
        )
        assert ev["ev_total"] < ev["custo"]
        assert ev["retorno_pct"] < 100.0


def test_multiplicador_de_rateio_aumenta_o_ev():
    base = valor_esperado_aposta(1e9, 3e8, 3.5e8, 5e8, multiplicador_rateio=1.0)
    bom = valor_esperado_aposta(1e9, 3e8, 3.5e8, 5e8, multiplicador_rateio=1.4)
    assert bom["ev_total"] > base["ev_total"]
    # o ganho é proporcional ao multiplicador, com pequena atenuação pelo rateio da sena
    assert 1.15 < bom["ev_total"] / base["ev_total"] <= 1.41


# ---------------------------------------------------------------------------
# Paciência
# ---------------------------------------------------------------------------
def test_tempo_ate_primeiro_acerto():
    r = tempo_ate_primeiro_acerto(P_QUADRA, apostas_por_semana=3.0, confianca=0.5)
    # mediana do geométrico = ln(0.5)/ln(1-p) ≈ ln(2)/p
    assert math.isclose(r["apostas_necessarias"], math.log(2) / P_QUADRA, rel_tol=0.02)
    assert r["anos"] > 10


def test_tabela_paciencia_ordena_por_confianca():
    df = tabela_paciencia()
    sena = df[df["faixa"] == "Sena"]
    assert list(sena["apostas"]) == sorted(sena["apostas"])
    assert len(df) == 12


# ---------------------------------------------------------------------------
# Rodas (covering / lotto designs)
# ---------------------------------------------------------------------------
def test_roda_garante_quadra_com_pool_pequeno():
    from modules.roda import construir_roda

    roda = construir_roda(list(range(1, 11)), t=4, m=6)
    assert roda.garantia_verificada
    assert roda.cenarios_nao_cobertos == 0
    assert roda.n_blocos == 3                     # ótimo conhecido para v=10
    assert all(len(b) == 6 for b in roda.blocos)
    assert roda.custo_total == roda.n_blocos * 6.0


def test_roda_verificada_exaustivamente_v12():
    from modules.roda import construir_roda

    roda = construir_roda(list(range(1, 13)), t=4, m=6)
    assert roda.garantia_verificada
    assert roda.cenarios_testados == math.comb(12, 6)
    assert roda.n_blocos <= 8


def test_limites_inferiores():
    from modules.roda import limite_contagem, limite_schonheim

    assert limite_schonheim(10, 6, 4) >= 1
    assert limite_schonheim(10, 6, 1) == math.ceil(10 / 6)
    lb = limite_contagem(15, 6, 6, 4)
    assert lb >= 2 and lb < 24        # limite elementar é frouxo, mas válido


def test_probabilidade_pool_atingido_e_pequena():
    from modules.roda import construir_roda

    roda = construir_roda(list(range(1, 16)), t=4, m=6)
    assert math.isclose(roda.p_pool_atingido, math.comb(15, 6) / 50063860, rel_tol=1e-9)
    assert roda.p_pool_atingido < 0.0002
