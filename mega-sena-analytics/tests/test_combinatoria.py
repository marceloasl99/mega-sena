"""Testes de combinatória de carteiras."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.combinatoria import (
    contar_combinacoes_carteira,
    expandir_combinacoes_6,
    formatar_aposta,
    metricas_cobertura_carteira,
    normalizar_aposta,
)
from modules.probabilidades import TOTAL_COMBINACOES_SENA


def test_normalizar_aposta_valida():
    assert normalizar_aposta([56, 3, 44, 9, 27, 12]) == (3, 9, 12, 27, 44, 56)


def test_normalizar_aposta_invalida():
    with pytest.raises(ValueError):
        normalizar_aposta([1, 2, 3, 4, 5, 5])
    with pytest.raises(ValueError):
        normalizar_aposta([1, 2, 3, 4, 5])
    with pytest.raises(ValueError):
        normalizar_aposta([1, 2, 3, 4, 5, 61])


def test_expandir_combinacoes_6():
    assert len(expandir_combinacoes_6([1, 2, 3, 4, 5, 6, 7])) == 7
    assert len(expandir_combinacoes_6(list(range(1, 9)))) == 28


def test_contar_sem_duplicatas():
    cart = [(1, 2, 3, 4, 5, 6), (7, 8, 9, 10, 11, 12)]
    info = contar_combinacoes_carteira(cart)
    assert info["combinacoes_compradas"] == 2
    assert info["combinacoes_unicas"] == 2
    assert info["combinacoes_repetidas"] == 0


def test_contar_com_duplicata():
    cart = [(1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 6)]
    info = contar_combinacoes_carteira(cart)
    assert info["combinacoes_compradas"] == 2
    assert info["combinacoes_unicas"] == 1
    assert info["combinacoes_repetidas"] == 1


def test_metricas_carteira_33_jogos():
    cart = [tuple(sorted(__import__('random').sample(range(1, 61), 6))) for _ in range(33)]
    # força unicidade
    cart = list(dict.fromkeys(cart))
    m = metricas_cobertura_carteira(cart, preco_simples=6.0)
    assert m["custo_total"] == round(len(cart) * 6.0, 2)
    assert m["combinacoes_unicas"] == len(cart)
    assert m["p_sena"] == len(cart) / TOTAL_COMBINACOES_SENA
    assert 0 < m["cobertura_dezenas_pct"] <= 100
    assert m["pares_unicos"] > 0


def test_formatar_aposta():
    assert formatar_aposta((1, 12, 23, 34, 45, 56)) == "01 - 12 - 23 - 34 - 45 - 56"
