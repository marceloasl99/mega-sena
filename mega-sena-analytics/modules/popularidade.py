"""
Modelo empírico de POPULARIDADE de combinações (seleção consciente) da Mega-Sena.

Por que este módulo existe
--------------------------
Em uma loteria justa, todos os C(60,6) = 50.063.860 sêxtuplos têm exatamente a mesma
probabilidade de sair — nenhuma estatística de sorteios passados muda isso. O ÚNICO
efeito real, calibrável e explorável pelo apostador é outro: **o prêmio é rateado
entre os acertadores**. Se você ganhar com uma combinação impopular, divide o prêmio
com menos gente.

A literatura internacional mede exatamente este efeito:

* Chernoff (1981), "How to Beat the Massachusetts Numbers Game";
* Joe (1987, 1990), Lotto 6/49 canadense — números impopulares aumentam o retorno esperado;
* Stern & Cover (1989, JASA), entropia máxima para estimar bilhetes escolhidos;
* Haigh (1997, JRSS-A) e Simon (1998, J. Risk & Uncertainty), loteria do Reino Unido;
* Cox, Daniell & Nicole (1998, The Statistician), "dobrando o ganho esperado" no Reino Unido;
* Baker & McHale (2009, JRSS-A), superdispersão do número de ganhadores;
* Polin, Ben Isaac & Aharon (2021), 800 milhões de escolhas manuais em Israel;
* Moffitt & Ziemba (2018), o caso limite "comprar o pote" no 6/49 canadense.

Como medimos isso com dados brasileiros
---------------------------------------
O resultado oficial de cada concurso publica quantos bilhetes acertaram 4, 5 e 6
dezenas. Se N bilhetes foram vendidos e a combinação sorteada não tem nada de
especial, o número esperado de ganhadores de quadra é N * P(quadra). Logo:

    taxa_de_rateio_i = ganhadores_quadra_i / (N_i * P_quadra)

mede quanta gente escolheu (aproximadamente) aquela combinação. Com N_i em
circulação estimado de forma independente pela arrecadação oficial do concurso
(arrecadação / preço da aposta simples da época), a taxa mede POPULARIDADE, não
volume de vendas.

Ajustamos então, por mínimos quadrados robustos (HC1), o log da taxa contra
características da combinação sorteada. A base tem 2.030 concursos com arrecadação
publicada (2009-2026) e ~5.000 ganhadores de quadra por concurso, o que dá alta
resolução para estimar o efeito.

Resultado principal (ver `resultados_modelo`):
* cada dezena entre 1 e 31 multiplica os ganhadores esperados por ~1,11
  (efeito "aniversário": as pessoas jogam datas);
* cada dezena entre 1 e 12 multiplica por ~1,12 (meses, dia do mês);
* dezenas redondas (10, 20, ..., 60) reduzem em ~7%; pares consecutivos reduzem
  em ~5%.

Honestidade estatística
-----------------------
O R² do modelo é ~0,14: a maior parte da variação do número de ganhadores é ruído
e variação de vendas. O que importa é a significância dos coeficientes (t = 19 e 14)
e a estabilidade fora da amostra (correlação 0,65 ao prever 2020-2026 com
coeficientes estimados só até 2019; mesma direção na faixa da quina).

Limite duro que este módulo respeita
------------------------------------
O multiplicador máximo de valor esperado obtido é da ordem de 1,5x. Isso move um
retorno esperado de ~-56% para ~-35%. **Nunca** torna a aposta positiva.
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from modules.base_enriquecida import (
    P_QUADRA,
    P_QUINA,
    P_SENA,
    carregar_base_completa,
)

RAIZ = Path(__file__).resolve().parent.parent
MODELO_JSON = RAIZ / "data" / "modelo_popularidade.json"

DEZENAS_ANIVERSARIO = 31   # dias do mês
DEZENAS_MESES = 12         # meses
DEZENAS_REDONDAS = (10, 20, 30, 40, 50, 60)

#: Especificação final do modelo: nome -> (descrição, função que extrai da aposta)
ESPECIFICACAO: List[Tuple[str, str]] = [
    ("n_le31", "dezenas de 1 a 31 (datas de aniversário)"),
    ("n_le12", "dezenas de 1 a 12 (meses do ano)"),
    ("n_mult10", "dezenas redondas (10, 20, 30, 40, 50, 60)"),
    ("consec", "pares consecutivos dentro do jogo"),
    ("pares", "dezenas pares"),
]

#: Candidatos avaliados e descartados (mantidos para transparência)
CANDIDATOS_DESCARTADOS = [
    (">=1 dezena igual ao dia/mês do sorteio", +0.020, 1.2),
    ("dezenas repetidas do concurso anterior", -0.017, -1.1),
    ("dezenas na 1ª linha do volante (1-10)", +0.019, 0.9),
]


# ---------------------------------------------------------------------------
# Extração de features
# ---------------------------------------------------------------------------
def features_combinacao(dezenas: Sequence[int]) -> Dict[str, float]:
    """Computa as covariáveis do modelo para uma combinação (6 dezenas)."""
    nums = sorted(int(d) for d in dezenas)
    arr = np.asarray(nums)
    consec = int(np.sum(np.diff(arr) == 1)) if len(arr) > 1 else 0
    return {
        "n_le31": float(np.sum(arr <= DEZENAS_ANIVERSARIO)),
        "n_le12": float(np.sum(arr <= DEZENAS_MESES)),
        "n_mult10": float(np.sum(np.isin(arr, DEZENAS_REDONDAS))),
        "consec": float(consec),
        "pares": float(np.sum(arr % 2 == 0)),
    }


def features_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Constrói a matriz de covariáveis para todos os concursos de um DataFrame."""
    dez = df[[f"d{i}" for i in range(1, 7)]].to_numpy().astype(int)
    out = pd.DataFrame(index=df.index)
    out["n_le31"] = (dez <= DEZENAS_ANIVERSARIO).sum(axis=1)
    out["n_le12"] = (dez <= DEZENAS_MESES).sum(axis=1)
    out["n_mult10"] = np.isin(dez, DEZENAS_REDONDAS).sum(axis=1)
    out["consec"] = (np.diff(np.sort(dez, axis=1), axis=1) == 1).sum(axis=1)
    out["pares"] = (dez % 2 == 0).sum(axis=1)
    return out


# ---------------------------------------------------------------------------
# Estimação (OLS robusto em log-escala — quase-verossimilhança Poisson)
# ---------------------------------------------------------------------------
def _ols_hc1(X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
    """OLS com erros-padrão robustos à heterocedasticidade (HC1)."""
    n, k = X.shape
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = (X * resid[:, None]).T @ (X * resid[:, None])
    cov = XtX_inv @ meat @ XtX_inv * (n / (n - k))
    se = np.sqrt(np.diag(cov))
    r2 = 1.0 - resid.var() / y.var() if y.var() > 0 else 0.0
    return {"beta": beta, "se": se, "resid": resid, "r2": float(r2), "n": n, "k": k}


def preparar_amostra(df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Filtra os concursos com arrecadação publicada e calcula a taxa de rateio."""
    df = carregar_base_completa() if df is None else df.copy()
    d = df[df["arrecadacao"].notna() & (df["arrecadacao"] > 0)].copy()
    if d.empty:
        raise ValueError("Nenhum concurso com arrecadação publicada — base incompleta.")
    d["bilhetes_estimados"] = d["arrecadacao"] / d["preco_simples"]
    d["esperado_quadra"] = d["bilhetes_estimados"] * P_QUADRA
    # Piso de 500 quadras esperadas: evita taxas explosivas em concursos antigos
    # de baixa arrecadação (ex.: 1998, quando as vendas eram uma fração das atuais).
    d = d[d["esperado_quadra"] >= 500].copy()
    d["taxa_rateio_quadra"] = d["ganhadores_quadra"] / d["esperado_quadra"]
    return d.reset_index(drop=True)


def estimar_modelo(
    df: Optional[pd.DataFrame] = None,
    ano_corte_validação: int = 2019,
) -> Dict[str, Any]:
    """
    Estima o modelo de popularidade e devolve coeficientes, erros-padrão,
    estatísticas de ajuste e validação fora da amostra.
    """
    d = preparar_amostra(df)
    Xdf = features_dataframe(d)
    y = np.log(d["taxa_rateio_quadra"].clip(lower=1e-6).to_numpy(dtype=float))
    X = np.column_stack([np.ones(len(d)), Xdf.to_numpy(dtype=float)])
    nomes = ["intercepto"] + list(Xdf.columns)

    fit = _ols_hc1(X, y)
    coefs = []
    for nm, b, s in zip(nomes, fit["beta"], fit["se"]):
        t = float(b / s) if s > 0 else float("nan")
        coefs.append(
            {
                "variavel": nm,
                "coeficiente": float(b),
                "erro_padrao": float(s),
                "t": t,
                "p_valor": float(2 * (1 - stats.norm.cdf(abs(t)))) if np.isfinite(t) else float("nan"),
                "multiplicador_por_unidade": float(math.exp(b)),
                "descricao": dict(ESPECIFICACAO).get(nm, "constante"),
            }
        )

    # Validação fora da amostra (treino até ano_corte, teste depois)
    ano = d["ano"].to_numpy()
    treino = ano <= ano_corte_validação
    valida = ~treino
    corr_val = float("nan")
    if treino.sum() > 50 and valida.sum() > 50:
        b_tr, *_ = np.linalg.lstsq(X[treino], y[treino], rcond=None)
        pred = X[valida] @ b_tr
        corr_val = float(np.corrcoef(pred, y[valida])[0, 1])

    # Robutez por faixa: mesma direção para a quina?
    y5 = np.log(
        (d["ganhadores_quina"] / (d["bilhetes_estimados"] * P_QUINA)).clip(lower=1e-3).to_numpy(dtype=float)
    )
    fit5 = _ols_hc1(X, y5)
    direcoes_quina = {
        nm: float(math.exp(b)) for nm, b in zip(nomes[1:], fit5["beta"][1:])
    }

    return {
        "n_concursos": int(fit["n"]),
        "periodo": f"{int(d['ano'].min())}-{int(d['ano'].max())}",
        "r2": fit["r2"],
        "resid_sd_log": float(np.std(fit["resid"], ddof=1)),
        "coeficientes": coefs,
        "descartados": [
            {"variavel": v, "coeficiente": c, "t": t} for v, c, t in CANDIDATOS_DESCARTADOS
        ],
        "validacao_fora_da_amostra": {
            "ano_corte": ano_corte_validação,
            "n_teste": int(valida.sum()),
            "correlacao_previsto_observado": corr_val,
        },
        "robustez_faixa_quina": direcoes_quina,
        "caveats": [
            "R² ~0,14: a maior parte da variação do número de ganhadores é ruído de vendas e Poisson.",
            "A contagem oficial de ganhadores de quadra é sistematicamente ~1,5x o esperado por N*p4 "
            "(compatível com cotas de bolão contadas como acertadores), o que é absorvido pelo intercepto.",
            "O modelo foi calibrado na faixa da QUADRA; assume-se que o multiplicador de rateio se "
            "aplique igualmente a quina e sena (mesmo mecanismo de divisão do prêmio).",
        ],
    }


def salvar_modelo(resultado: Optional[Dict[str, Any]] = None) -> Path:
    res = resultado or estimar_modelo()
    MODELO_JSON.write_text(
        json.dumps(res, ensure_ascii=False, indent=2, default=float), encoding="utf-8"
    )
    return MODELO_JSON


def carregar_modelo() -> Dict[str, Any]:
    if MODELO_JSON.exists():
        return json.loads(MODELO_JSON.read_text(encoding="utf-8"))
    res = estimar_modelo()
    salvar_modelo(res)
    return res


# ---------------------------------------------------------------------------
# Índice de popularidade de uma combinação
# ---------------------------------------------------------------------------
@dataclass
class IndicePopularidade:
    """Resultado do índice de popularidade de uma combinação."""

    dezenas: Tuple[int, ...]
    indice_popularidade: float          # 1,00 = combinação média
    multiplicador_valor_esperado: float  # quanto o valor esperado cresce vs. a média
    ganhadores_quadra_relativos: float   # ganhadores esperados vs. média
    rotulo: str
    componentes: Dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _beta_por_nome(modelo: Dict[str, Any]) -> Dict[str, float]:
    return {c["variavel"]: c["coeficiente"] for c in modelo["coeficientes"]}


def _log_indice_bruto(dezenas: Sequence[int], beta: Dict[str, float]) -> float:
    feats = features_combinacao(dezenas)
    return float(sum(beta.get(k, 0.0) * v for k, v in feats.items()))


@dataclass
class CalibracaoPopularidade:
    """
    Referência de normalização: média de exp(log-indice) sobre uma amostra uniforme
    de combinações (o "apostador aleatório"), de modo que índice 1,00 = média.
    """

    referencia_log: float
    n_amostra: int


def calibrar_referencia(modelo: Optional[Dict[str, Any]] = None, n: int = 300_000, seed: int = 7) -> float:
    """Média de exp(log-indice) sobre n combinações sorteadas uniformemente."""
    beta = _beta_por_nome(modelo or carregar_modelo())
    rng = np.random.default_rng(seed)
    valores = np.empty(n)
    for i in range(n):
        comb = rng.choice(np.arange(1, 61), size=6, replace=False)
        valores[i] = math.exp(_log_indice_bruto(comb, beta))
    return float(np.log(valores.mean()))


_REFERENCIA_CACHE: Dict[str, float] = {}


def indice_popularidade(
    dezenas: Sequence[int],
    modelo: Optional[Dict[str, Any]] = None,
    forcar_recalibracao: bool = False,
) -> IndicePopularidade:
    """
    Índice de popularidade de uma combinação (1,00 = média dos apostadores).

    `multiplicador_valor_esperado` = 1 / índice: quanto o VALOR ESPERADO da aposta
    aumenta (ou diminui) em relação a uma aposta média, apenas pelo efeito de rateio.
    """
    modelo = modelo or carregar_modelo()
    beta = _beta_por_nome(modelo)
    nums = tuple(sorted(int(d) for d in dezenas))
    if len(nums) != 6:
        raise ValueError("O índice de popularidade pressupõe uma combinação de 6 dezenas (aposta simples).")

    if forcar_recalibracao or "ref" not in _REFERENCIA_CACHE:
        ref = modelo.get("referencia_log")
        if ref is None:
            ref = calibrar_referencia(modelo)
            modelo["referencia_log"] = ref
            try:
                MODELO_JSON.write_text(json.dumps(modelo, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
            except OSError:  # pragma: no cover
                pass
        _REFERENCIA_CACHE["ref"] = float(ref)

    log_ind = _log_indice_bruto(nums, beta) - _REFERENCIA_CACHE["ref"]
    indice = float(math.exp(log_ind))
    mult = 1.0 / indice if indice > 0 else float("inf")

    if indice < 0.85:
        rotulo = "impopular (bom para rateio)"
    elif indice < 1.15:
        rotulo = "média"
    elif indice < 1.6:
        rotulo = "popular (rateio ruim)"
    else:
        rotulo = "muito popular (rateio muito ruim)"

    feats = features_combinacao(nums)
    componentes = {k: float(math.exp(beta.get(k, 0.0) * v)) for k, v in feats.items()}
    return IndicePopularidade(
        dezenas=nums,
        indice_popularidade=round(indice, 4),
        multiplicador_valor_esperado=round(mult, 4),
        ganhadores_quadra_relativos=round(indice, 4),
        rotulo=rotulo,
        componentes=componentes,
    )


def distribuicao_do_indice(
    modelo: Optional[Dict[str, Any]] = None, n: int = 100_000, seed: int = 11
) -> pd.DataFrame:
    """Distribuição do índice de popularidade sobre apostas uniformemente aleatórias."""
    modelo = modelo or carregar_modelo()
    beta = _beta_por_nome(modelo)
    indice_popularidade([1, 2, 3, 4, 5, 6], modelo)  # garante calibração
    ref = _REFERENCIA_CACHE["ref"]
    rng = np.random.default_rng(seed)
    vals = np.empty(n)
    for i in range(n):
        comb = rng.choice(np.arange(1, 61), size=6, replace=False)
        vals[i] = math.exp(_log_indice_bruto(comb, beta) - ref)
    return pd.DataFrame({"indice_popularidade": vals})


def resumo_distribuicao(modelo: Optional[Dict[str, Any]] = None, n: int = 50_000) -> Dict[str, float]:
    df = distribuicao_do_indice(modelo, n=n)
    v = df["indice_popularidade"]
    return {
        "min": round(float(v.min()), 3),
        "p05": round(float(v.quantile(0.05)), 3),
        "mediana": round(float(v.median()), 3),
        "p95": round(float(v.quantile(0.95)), 3),
        "max": round(float(v.max()), 3),
        "multiplicador_maximo_ev": round(1.0 / float(v.min()), 3),
    }


def melhor_combinacao_impopular(
    dezenas_disponiveis: Optional[Iterable[int]] = None,
    n_retornos: int = 5,
    modelo: Optional[Dict[str, Any]] = None,
    seed: int = 3,
    iteracoes_busca: int = 20_000,
    modo: str = "completo",
) -> List[IndicePopularidade]:
    """
    Busca local (hill-climbing com reinícios) pela combinação de menor índice de
    popularidade dentro do conjunto de dezenas permitido.

    Não aumenta a chance de acerto — apenas reduz o rateio esperado do prêmio.

    modo='conservador' ignora os efeitos de borda (dezenas redondas, pares
    consecutivos) e usa apenas o efeito de aniversário/meses, que é o mais bem
    identificado (t ≈ 20). Evita extrapolar o modelo para o canto do espaço onde
    ele não foi observado (ex.: 4 pares consecutivos, nunca sorteados).
    """
    modelo = modelo or carregar_modelo()
    beta = _beta_por_nome(modelo)
    if modo == "conservador":
        beta = {k: (v if k in ("n_le31", "n_le12") else 0.0) for k, v in beta.items()}
    universo = sorted(int(d) for d in (dezenas_disponiveis or range(1, 61)))
    if len(universo) < 6:
        raise ValueError("É necessário ao menos 6 dezenas disponíveis.")
    rng = np.random.default_rng(seed)

    achados: Dict[Tuple[int, ...], float] = {}
    for _ in range(max(1, n_retornos)):
        atual = tuple(sorted(rng.choice(universo, size=6, replace=False)))
        melhor_log = _log_indice_bruto(atual, beta)
        for _ in range(iteracoes_busca // max(1, n_retornos)):
            i = int(rng.integers(0, 6))
            cand_num = int(universo[rng.integers(0, len(universo))])
            if cand_num in atual:
                continue
            cand = tuple(sorted(atual[:i] + (cand_num,) + atual[i + 1:]))
            log_c = _log_indice_bruto(cand, beta)
            if log_c < melhor_log:
                atual, melhor_log = cand, log_c
        achados[atual] = melhor_log

    ordenados = sorted(achados.items(), key=lambda kv: kv[1])[:n_retornos]
    return [indice_popularidade(c, modelo) for c, _ in ordenados]


def comparar_com_historico(modelo: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """
    Compara a taxa de rateio observada por faixa de `n_le31` — evidência direta do
    efeito de aniversário, independente do modelo.
    """
    d = preparar_amostra()
    d["n_le31"] = features_dataframe(d)["n_le31"]
    g = (
        d.groupby("n_le31")
        .agg(
            concursos=("concurso", "count"),
            taxa_rateio_mediana=("taxa_rateio_quadra", "median"),
            taxa_rateio_p25=("taxa_rateio_quadra", lambda s: s.quantile(0.25)),
            taxa_rateio_p75=("taxa_rateio_quadra", lambda s: s.quantile(0.75)),
            ganhadores_quadra_mediana=("ganhadores_quadra", "median"),
        )
        .reset_index()
        .round(3)
    )
    return g


if __name__ == "__main__":  # pragma: no cover
    res = estimar_modelo()
    salvar_modelo(res)
    print(f"Modelo estimado em {res['n_concursos']} concursos ({res['periodo']}); R² = {res['r2']:.3f}")
    print(f"{'variavel':<10}{'coef':>9}{'t':>8}{'multiplicador':>15}  descricao")
    for c in res["coeficientes"]:
        print(
            f"{c['variavel']:<10}{c['coeficiente']:>+9.4f}{c['t']:>8.1f}"
            f"{c['multiplicador_por_unidade']:>15.3f}  {c['descricao']}"
        )
    print("Validação fora da amostra:", res["validacao_fora_da_amostra"])
    print("Resumo do índice:", resumo_distribuicao())
    print("\nEvidência direta (taxa de rateio por nº de dezenas <= 31):")
    print(comparar_com_historico().to_string(index=False))
    for modo in ("conservador", "completo"):
        print(f"\nCombinações mais impopulares (modo {modo}):")
        for r in melhor_combinacao_impopular(modo=modo):
            print(
                "  ",
                " - ".join(f"{d:02d}" for d in r.dezenas),
                f"índice={r.indice_popularidade} x{r.multiplicador_valor_esperado}",
            )
