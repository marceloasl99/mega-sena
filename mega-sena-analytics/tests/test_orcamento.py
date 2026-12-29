"""Testes de orçamento, bolão e recomendações."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.bolao import (
    ErroAcordoBolao,
    calcular_divisao_equalitaria,
    calcular_orcamento_disponivel,
    montar_tabela_participantes,
    planejar_recibos_bolao_caixa,
    REGRAS_BOLAO_CAIXA,
)
from modules.combinatoria import metricas_cobertura_carteira
from modules.gerador_apostas import gerar_carteira, validar_plano_orcamento
from modules.otimizador import comparar_cenarios_e_recomendar, gerar_cenarios_orcamento


def test_divisao_equalitaria_soma_exata():
    partes = calcular_divisao_equalitaria(200.0, 3)
    assert abs(sum(partes) - 200.0) < 0.011
    assert len(partes) == 3


def test_orcamento_disponivel_tarifa():
    calc = calcular_orcamento_disponivel(200.0, 0.0, 0.0)
    assert calc["disponivel_valor_facial_apostas"] == 200.0
    calc2 = calcular_orcamento_disponivel(200.0, 0.0, 35.0)
    assert calc2["disponivel_valor_facial_apostas"] < 200.0
    assert calc2["tarifa_servico_estimado"] > 0


def test_validar_plano_nao_estoura_orcamento():
    custo = validar_plano_orcamento({6: 33}, 200.0, 6.0)
    assert custo == 198.0
    with pytest.raises(ValueError):
        validar_plano_orcamento({6: 100}, 200.0, 6.0)


def test_gerar_carteira_respeita_orcamento_e_semente():
    c1 = gerar_carteira("aleatoria", {6: 10}, 100.0, seed=7)
    c2 = gerar_carteira("aleatoria", {6: 10}, 100.0, seed=7)
    assert c1 == c2
    met = metricas_cobertura_carteira(c1, preco_simples=6.0)
    assert met["custo_total"] <= 100.0 + 1e-9
    assert met["combinacoes_repetidas"] == 0


def test_cenarios_orcamento_200():
    cen = gerar_cenarios_orcamento(200.0)
    viaveis = [c for c in cen if c["viavel"]]
    assert len(viaveis) >= 4
    assert all(c["custo"] <= 200.0 + 1e-9 for c in viaveis)


def test_recomendacao_declara_empate_sena():
    rec = comparar_cenarios_e_recomendar(orcamento=200.0, participantes=4, seed=42)
    exp = rec["explicacao"]
    assert exp["codigo_recomendado"] is not None
    # Com orçamento de 200, cenários A e F devem empatar em combinações únicas (33)
    assert exp["max_combinacoes_unicas"] == 33


def test_recibos_caixa_agrupam_por_modalidade():
    cart = [(1, 2, 3, 4, 5, 6)] * 12 + [(1, 2, 3, 4, 5, 6, 7)] * 3
    plano = planejar_recibos_bolao_caixa(cart, n_cotas=4, tarifa_servico_pct=0.0)
    df = plano["recibos"]
    # 12 jogos de 6 dez -> 2 recibos (10+2); 3 de 7 dez -> 1 recibo
    assert plano["n_recibos"] == 3
    assert set(df["dezenas_por_jogo"]) == {6, 7}
    assert plano["total_facial"] == pytest.approx(12 * 6.0 + 3 * 42.0)


def test_montar_tabela_participantes_rateio():
    partes = montar_tabela_participantes(
        [
            {"nome": "Ana", "contribuicao": 100.0, "cotas": 1},
            {"nome": "Bia", "contribuicao": 100.0, "cotas": 1},
        ],
        custo_total_bolao=198.0,
        premio_simulado_sena=1000.0,
    )
    assert len(partes) == 2
    assert abs(partes["Rateio Sena líq. (R$)"].sum() - 730.0) < 0.02  # 1000 * 0.73


def test_regras_caixa_6_dezenas():
    r6 = REGRAS_BOLAO_CAIXA[6]
    assert r6["min_cotas"] == 2 and r6["max_cotas"] == 8
    assert r6["min_bolao"] == 18.0 and r6["max_bolao"] == 60.0
    assert r6["min_cota"] == 7.0
