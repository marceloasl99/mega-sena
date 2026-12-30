"""
Regras oficiais de premiação da Mega-Sena e VALOR ESPERADO real da aposta.

Por que este módulo existe
--------------------------
O projeto já calculava probabilidades corretas; faltava a outra metade da conta:
o dinheiro. Aqui ficam:

1. A estrutura oficial de distribuição da arrecadação (qual fração vira prêmio e
   como ela se divide entre sena, quina, quadra, acumulação e Mega da Virada);
2. O RETORNO EMPÍRICO real medido no histórico — soma de prêmios pagos dividida
   pela arrecadação, ano a ano (≈ 32,8%, consistente com o prêmio líquido oficial
   de 32,2% depois do imposto de renda retido na fonte);
3. O valor esperado de uma aposta em reais, decomponível por faixa, considerando
   o rateio (função do número esperado de co-acertadores);
4. O simulador da Mega da Virada, com acumulado e volume de vendas estimados;
5. O cálculo de "quantos anos de aposta" para determinada confiança de acerto.

Fontes normativas
-----------------
* Portaria SEAE nº 43/2009 (estrutura 35/19/19/22/5 sobre 46% de prêmio bruto);
* Manual de Produtos Loterias CAIXA v18 — Circular CAIXA Loterias nº 1.093, de
  05/09/2025 (nova estrutura: prêmio bruto 43,79%; 40% sena, 13% quina, 15%
  quadra, 22% acumulação p/ concursos de final 0 e 5, 10% Mega da Virada);
* Preço da aposta simples: R$ 6,00 a partir do concurso 2887 (10/07/2025).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from modules.base_enriquecida import P_QUADRA, P_QUINA, P_SENA, carregar_base_completa
from modules.probabilidades import PRECO_APOSTA_SIMPLES_PADRAO, TOTAL_COMBINACOES_SENA

RAIZ = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# 1. Estrutura oficial de repartição da arrecadação
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class RegraPremiacao:
    """Percentuais oficiais de repartição da arrecadação de um concurso regular."""

    nome: str
    vigencia: str
    premio_bruto_pct: float          # % da arrecadação destinado a prêmios
    sena_pct: float                  # % do prêmio bruto para a 1ª faixa
    quina_pct: float                 # % do prêmio bruto para a 2ª faixa
    quadra_pct: float                # % do prêmio bruto para a 3ª faixa
    acumulacao_0_5_pct: float        # % do prêmio bruto acumulado p/ concursos final 0 e 5
    virada_pct: float                # % do prêmio bruto reservado à Mega da Virada
    fonte: str = ""

    @property
    def total_pct(self) -> float:
        return (
            self.sena_pct + self.quina_pct + self.quadra_pct
            + self.acumulacao_0_5_pct + self.virada_pct
        )


REGRA_ATUAL = RegraPremiacao(
    nome="Vigente (desde set/2025)",
    vigencia="Manual de Produtos Loterias CAIXA v18 — Circular CAIXA Loterias 1.093/2025",
    premio_bruto_pct=43.79,
    sena_pct=40.0,
    quina_pct=13.0,
    quadra_pct=15.0,
    acumulacao_0_5_pct=22.0,
    virada_pct=10.0,
    fonte="https://www.caixa.gov.br/Downloads/loterias-manual-de-produtos/MANUAL_DE_PRODUTOS_v18.pdf",
)

REGRA_ANTERIOR = RegraPremiacao(
    nome="Anterior (2009-2025)",
    vigencia="Portaria SEAE nº 43/2009",
    premio_bruto_pct=46.0,
    sena_pct=35.0,
    quina_pct=19.0,
    quadra_pct=19.0,
    acumulacao_0_5_pct=22.0,
    virada_pct=5.0,
    fonte="https://www.normasbrasil.com.br/norma/portaria-43-2009_213072.html",
)

#: Imposto de renda retido na fonte sobre prêmios (referência histórica: 13,8% do
#: prêmio bruto, resultando em prêmio líquido de 32,2% da arrecadação).
IR_PREMIOS_PCT = 13.8


def tabela_regras() -> pd.DataFrame:
    """Comparativo das estruturas de repartição (atual x anterior)."""
    linhas = []
    for r in (REGRA_ANTERIOR, REGRA_ATUAL):
        linhas.append(
            {
                "regra": r.nome,
                "vigencia": r.vigencia,
                "premio_bruto_pct": r.premio_bruto_pct,
                "sena_pct": r.sena_pct,
                "quina_pct": r.quina_pct,
                "quadra_pct": r.quadra_pct,
                "acumulacao_0_5_pct": r.acumulacao_0_5_pct,
                "virada_pct": r.virada_pct,
                "payout_sobre_arrecadacao_pct": round(
                    r.premio_bruto_pct * (r.sena_pct + r.quina_pct + r.quadra_pct) / 100.0, 2
                ),
            }
        )
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# 2. Retorno empírico medido no histórico
# ---------------------------------------------------------------------------
def retorno_empirico_por_ano(df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """
    Mede, concurso a concurso, quanto foi pago em prêmios / quanto foi arrecadado.

    É o teste definitivo de honestidade do projeto: mostra com dados próprios da
    CAIXA que o apostador recebe de volta ~1/3 do que apostou.
    """
    d = carregar_base_completa() if df is None else df.copy()
    premios = np.vstack(
        [
            d["premio_sena"].fillna(0).to_numpy(dtype=float),
            d["premio_quina"].fillna(0).to_numpy(dtype=float),
            d["premio_quadra"].fillna(0).to_numpy(dtype=float),
        ]
    ).T
    ganhadores = d[["ganhadores_sena", "ganhadores_quina", "ganhadores_quadra"]].fillna(0).to_numpy(dtype=float)
    d = d.assign(pago=(premios * ganhadores).sum(axis=1))
    v = d[d["arrecadacao"].notna() & (d["arrecadacao"] > 0)].copy()

    g = (
        v.groupby("ano")
        .agg(concursos=("concurso", "count"), arrecadacao=("arrecadacao", "sum"), pago=("pago", "sum"))
        .reset_index()
    )
    g["retorno_sobre_arrecadacao"] = (g["pago"] / g["arrecadacao"]).round(4)
    return g


def retorno_empirico_global(df: Optional[pd.DataFrame] = None) -> Dict[str, float]:
    g = retorno_empirico_por_ano(df)
    total_ret = float(g["pago"].sum() / g["arrecadacao"].sum())
    return {
        "retorno_sobre_arrecadacao": round(total_ret, 4),
        "perda_por_real_apostado": round(1.0 - total_ret, 4),
        "retorno_teorico_regra_atual": round(REGRA_ATUAL.premio_bruto_pct / 100.0, 4),
        "retorno_liquido_oficial_apos_ir": round(
            REGRA_ATUAL.premio_bruto_pct * (1 - IR_PREMIOS_PCT / 100.0) / 100.0, 4
        ),
        "concursos_medidos": int(g["concursos"].sum()),
        "anos": f"{int(g['ano'].min())}-{int(g['ano'].max())}",
    }


# ---------------------------------------------------------------------------
# 3. Rateio: quanto vale ganhar quando N pessoas jogam
# ---------------------------------------------------------------------------
def fator_rateio_esperado(lam: float) -> float:
    """
    E[ 1 / (1 + X) ] com X ~ Poisson(lam).

    Interpretação: se `lam` é o número esperado de OUTROS ganhadores na mesma faixa,
    este é o fator pelo qual o prêmio individual é multiplicado. Quando lam é
    grande, o prêmio é diluído; quando lam → 0, o fator → 1.
    """
    if lam <= 0:
        return 1.0
    k = np.arange(0, max(50, int(lam * 4) + 60))
    pmf = stats.poisson.pmf(k, lam)
    return float(np.sum(pmf / (1.0 + k)))


def pools_por_regra(arrecadacao: float, regra: RegraPremiacao = REGRA_ATUAL) -> Dict[str, float]:
    """Deriva, da arrecadação de um concurso, quanto vai para cada faixa (R$)."""
    premio_bruto = arrecadacao * regra.premio_bruto_pct / 100.0
    return {
        "premio_bruto": premio_bruto,
        "pool_sena": premio_bruto * regra.sena_pct / 100.0,
        "pool_quina": premio_bruto * regra.quina_pct / 100.0,
        "pool_quadra": premio_bruto * regra.quadra_pct / 100.0,
        "acumulacao_0_5": premio_bruto * regra.acumulacao_0_5_pct / 100.0,
        "reserva_virada": premio_bruto * regra.virada_pct / 100.0,
    }


def valor_esperado_aposta(
    pool_sena: float,
    pool_quina: float,
    pool_quadra: float,
    bilhetes_em_circulacao: float,
    multiplicador_rateio: float = 1.0,
    preco_aposta: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> Dict[str, float]:
    """
    Valor esperado (em R$) de UMA aposta simples de 6 dezenas, faixa por faixa.

    Os POTES de cada faixa são fixos (definidos pela regra a partir da arrecadação).
    O que varia é com quantas pessoas o pote é dividido: se λ = N·p é o número
    esperado de acertadores, o valor esperado recebido é

        EV_faixa = p_faixa · pote_faixa · E[1 / (1 + Poisson(λ))]

    Em faixas com muitos acertadores (quina/quadra) isso colapsa em pote/N: cada
    apostador recebe simplesmente a sua fração do pote. Na sena, a diluição é
    relevante e o fator E[1/(1+X)] mede a probabilidade de sair sozinho.

    Parâmetros
    ----------
    pool_sena, pool_quina, pool_quadra : R$ destinados a cada faixa.
    bilhetes_em_circulacao : apostas simples equivalentes vendidas no concurso.
    multiplicador_rateio : >1 para combinações IMPOPULARES (módulo popularidade).
    """
    lam_sena = bilhetes_em_circulacao * P_SENA
    lam_quina = bilhetes_em_circulacao * P_QUINA
    lam_quadra = bilhetes_em_circulacao * P_QUADRA

    ev_sena = P_SENA * pool_sena * fator_rateio_esperado(lam_sena) * multiplicador_rateio
    ev_quina = P_QUINA * pool_quina * fator_rateio_esperado(lam_quina) * multiplicador_rateio
    ev_quadra = P_QUADRA * pool_quadra * fator_rateio_esperado(lam_quadra) * multiplicador_rateio
    ev_total = ev_sena + ev_quina + ev_quadra

    return {
        "ev_sena": round(ev_sena, 4),
        "ev_quina": round(ev_quina, 4),
        "ev_quadra": round(ev_quadra, 4),
        "ev_total": round(ev_total, 4),
        "custo": round(preco_aposta, 2),
        "retorno_pct": round(ev_total / preco_aposta * 100.0, 2),
        "perda_esperada": round(preco_aposta - ev_total, 4),
        "ganhadores_esperados_sena": round(lam_sena, 3),
        "ganhadores_esperados_quina": round(lam_quina, 2),
        "ganhadores_esperados_quadra": round(lam_quadra, 1),
        "p_sena_sem_ninguem_mais": round(math.exp(-lam_sena), 5),
    }


def premios_tipicos_recentes(df: Optional[pd.DataFrame] = None, ultimos_n: int = 120) -> Dict[str, float]:
    """Mediana dos prêmios pagos nas últimas `ultimos_n` edições (valores nominais)."""
    d = carregar_base_completa() if df is None else df
    ult = d.tail(ultimos_n)
    return {
        "premio_quina_mediano": float(np.nanmedian(ult["premio_quina"])),
        "premio_quadra_mediano": float(np.nanmedian(ult["premio_quadra"])),
        "premio_sena_mediano": float(np.nanmedian(ult["premio_sena"])),
        "arrecadacao_mediana": float(np.nanmedian(ult["arrecadacao"])),
        "concursos_considerados": int(len(ult)),
    }


# ---------------------------------------------------------------------------
# 4. Mega da Virada: simulador do concurso especial
# ---------------------------------------------------------------------------
def historico_mega_da_virada(df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Série histórica das edições da Mega da Virada presentes na base."""
    d = carregar_base_completa() if df is None else df
    v = d[d["mega_da_virada"] == True].copy()  # noqa: E712
    cols = [
        "concurso", "data", "ganhadores_sena", "premio_sena",
        "ganhadores_quina", "premio_quina", "ganhadores_quadra",
        "premio_quadra", "arrecadacao",
    ]
    presente = [c for c in cols if c in v.columns]
    v = v[presente].copy()
    v["total_pago_sena"] = v["ganhadores_sena"] * v["premio_sena"].fillna(0)
    v["bilhetes_estimados"] = v["arrecadacao"] / 6.0
    return v.reset_index(drop=True)


def simular_mega_da_virada(
    premio_principal: float = 1_000_000_000.0,
    bilhetes_estimados: float = 500_000_000.0,
    premio_quina_tipico: Optional[float] = None,
    premio_quadra_tipico: Optional[float] = None,
    multiplicador_rateio: float = 1.0,
    preco_aposta: float = PRECO_APOSTA_SIMPLES_PADRAO,
    n_mc: int = 200_000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Valor esperado de uma aposta na Mega da Virada, com rateio simulado.

    O número de co-acertadores é amostrado de uma Poisson (não de um valor médio),
    o que captura corretamente a probabilidade de "ganhar sozinho".
    """
    tip = premios_tipicos_recentes()
    arrec_media = tip["arrecadacao_mediana"] or 50_000_000.0
    # Potes de quina/quadra que produziram os prêmios típicos observados
    pool_quina_tip = (arrec_media / preco_aposta) * P_QUINA * (
        premio_quina_tipico or tip["premio_quina_mediano"]
    )
    pool_quadra_tip = (arrec_media / preco_aposta) * P_QUADRA * (
        premio_quadra_tipico or tip["premio_quadra_mediano"]
    )

    lam_sena = bilhetes_estimados * P_SENA
    lam_quina = bilhetes_estimados * P_QUINA
    lam_quadra = bilhetes_estimados * P_QUADRA

    rng = np.random.default_rng(seed)
    x_sena = rng.poisson(lam_sena * multiplicador_rateio, n_mc)
    premio_sena_mc = premio_principal / (1.0 + x_sena)

    ev_sena = P_SENA * float(premio_sena_mc.mean()) * multiplicador_rateio
    ev_quina = (
        P_QUINA * pool_quina_tip * fator_rateio_esperado(lam_quina * multiplicador_rateio) * multiplicador_rateio
    )
    ev_quadra = (
        P_QUADRA * pool_quadra_tip * fator_rateio_esperado(lam_quadra * multiplicador_rateio) * multiplicador_rateio
    )
    ev = ev_sena + ev_quina + ev_quadra

    return {
        "premio_principal_considerado": premio_principal,
        "bilhetes_em_circulacao": bilhetes_estimados,
        "co_acertadores_esperados_sena": round(lam_sena * multiplicador_rateio, 2),
        "p_ganhar_sozinho": round(float(np.mean(x_sena == 0)), 5),
        "p_achatar_acima_10": round(float(np.mean(x_sena > 10)), 4),
        "premio_sena_esperado_por_ganhador": round(float(premio_sena_mc.mean()), 2),
        "ev_sena": round(ev_sena, 4),
        "ev_quina": round(ev_quina, 4),
        "ev_quadra": round(ev_quadra, 4),
        "ev_aposta_simples": round(ev, 4),
        "retorno_pct": round(ev / preco_aposta * 100.0, 2),
        "perda_esperada_por_aposta": round(preco_aposta - ev, 4),
        "multiplicador_rateio_aplicado": multiplicador_rateio,
    }


# ---------------------------------------------------------------------------
# 5. Paciência: quanto tempo até acertar
# ---------------------------------------------------------------------------
def tempo_ate_primeiro_acerto(
    p_sucesso: float,
    apostas_por_semana: float = 3.0,
    confianca: float = 0.5,
) -> Dict[str, float]:
    """
    Distribuição geométrica do tempo até o primeiro acerto.
    Retorna número de apostas e tempo em anos para a confiança informada.
    """
    if p_sucesso <= 0:
        raise ValueError("p_sucesso deve ser positivo.")
    n_apostas = math.log(1.0 - confianca) / math.log(1.0 - p_sucesso)
    return {
        "p_sucesso": p_sucesso,
        "confianca": confianca,
        "apostas_necessarias": round(n_apostas, 0),
        "anos": round(n_apostas / (apostas_por_semana * 52.0), 1),
        "custo_estimado_reais": round(n_apostas * PRECO_APOSTA_SIMPLES_PADRAO, 2),
    }


def tabela_paciencia(
    apostas_por_semana: float = 3.0,
    confiancas: Sequence[float] = (0.5, 0.9, 0.99),
) -> pd.DataFrame:
    """Tempo e custo para atingir 50%, 90% e 99% de confiança de acertar cada faixa."""
    linhas = []
    for faixa, p in (("Sena", P_SENA), ("Quina", P_QUINA), ("Quadra", P_QUADRA), ("Qualquer prêmio", P_SENA + P_QUINA + P_QUADRA)):
        for c in confiancas:
            r = tempo_ate_primeiro_acerto(p, apostas_por_semana, c)
            linhas.append(
                {
                    "faixa": faixa,
                    "confianca": f"{int(c * 100)}%",
                    "apostas": r["apostas_necessarias"],
                    "anos": r["anos"],
                    "custo_reais": r["custo_estimado_reais"],
                }
            )
    return pd.DataFrame(linhas)


if __name__ == "__main__":  # pragma: no cover
    print(tabela_regras().to_string(index=False))
    print()
    print("Retorno empírico global:", retorno_empirico_global())
    print()
    tip = premios_tipicos_recentes()
    print("Prêmios típicos (últimos 120 concursos):", {k: round(v, 2) for k, v in tip.items()})
    pools = pools_por_regra(tip["arrecadacao_mediana"] or 50_000_000.0)
    ev = valor_esperado_aposta(
        pool_sena=1_000_000_000.0,
        pool_quina=pools["pool_quina"],
        pool_quadra=pools["pool_quadra"],
        bilhetes_em_circulacao=500_000_000.0,
    )
    print("EV aposta simples na Virada (combo médio):", ev)
    print("Simulação MC:", simular_mega_da_virada())
    print()
    print(tabela_paciencia().to_string(index=False))
