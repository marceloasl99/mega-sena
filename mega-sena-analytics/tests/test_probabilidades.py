"""Testes das probabilidades exatas da Mega-Sena."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.probabilidades import (
    TOTAL_COMBINACOES_SENA,
    combinacoes_simples,
    preco_aposta,
    prob_exata_acertos,
    probabilidades_modalidade,
    tabela_modalidades,
    valor_esperado_premios_carteira,
)


def test_total_combinacoes_sena():
    assert TOTAL_COMBINACOES_SENA == 50_063_860
    assert combinacoes_simples(6) == 1
    assert combinacoes_simples(7) == 7
    assert combinacoes_simples(8) == 28
    assert combinacoes_simples(20) == 38_760


def test_preco_aposta():
    assert preco_aposta(6, 6.0) == 6.0
    assert preco_aposta(7, 6.0) == 42.0
    assert preco_aposta(8, 6.0) == 168.0


def test_prob_exata_sena_simples():
    assert abs(prob_exata_acertos(6, 6) - 1 / TOTAL_COMBINACOES_SENA) < 1e-15
    # Aposta de 8 dezenas = 28 combinações = 28x a probabilidade de uma simples
    assert abs(prob_exata_acertos(8, 6) - 28 / TOTAL_COMBINACOES_SENA) < 1e-15


def test_probabilidades_modalidade_chaves():
    info = probabilidades_modalidade(8, 6.0)
    assert info["custo"] == 168.0
    assert info["combinacoes_simples"] == 28
    assert info["p_qualquer_premio"] > info["p_sena"]
    assert abs(info["chance_sena_1_em"] - TOTAL_COMBINACOES_SENA / 28) < 1e-6


def test_tabela_modalidades_respeita_orcamento():
    df = tabela_modalidades(orcamento=200.0, preco_simples=6.0)
    assert len(df) == 15  # 6 a 20 dezenas
    assert (df["custo_total_bloco"] <= 200.0 + 1e-9).all()


def test_valor_esperado_linear():
    exp = valor_esperado_premios_carteira(33)
    assert abs(exp["esperado_senas"] - 33 / TOTAL_COMBINACOES_SENA) < 1e-15
