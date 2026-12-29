"""
Módulo de análise estatística rigorosa do histórico da Mega-Sena.

Respeita rigorosamente a estrutura probabilística do sorteio:
- Cada concurso sorteia 6 dezenas distintas entre 60 SEM reposição;
- As 60 frequências acumuladas têm soma fixa (6 * N) e covariância negativa
  Cov(C_i, C_j) = -Var(C_i) / 59;
- O teste global de aderência aplica o fator de correção exato sem reposição:
    Q = (59 / (60 * (1 - p))) * sum((C_i - E_i)^2 / E_i) ~ chi2(df=59)
  validado por simulações Monte Carlo de históricos completos de 6-em-60.
- Aplica correções de múltiplos testes: Bonferroni e Benjamini-Hochberg (FDR).

Nota científica: frequências passadas descrevem o histórico; sob sorteios justos,
não alteram a probabilidade futura (10% por dezena em cada concurso).
"""

from __future__ import annotations

import itertools
import math
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

UNIVERSO = 60
SORTEADAS = 6
P_TEORICA = SORTEADAS / UNIVERSO  # 0.10


def _wilson_ci(sucessos: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Intervalo de confiança de Wilson para proporção binomial."""
    if n <= 0:
        return (0.0, 0.0)
    z = stats.norm.ppf(1.0 - alpha / 2.0)
    phat = sucessos / n
    denom = 1.0 + z * z / n
    centro = (phat + z * z / (2.0 * n)) / denom
    margem = (z * math.sqrt((phat * (1.0 - phat) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, centro - margem), min(1.0, centro + margem))


def benjamini_hochberg(p_valores: np.ndarray) -> np.ndarray:
    """Ajuste de p-valores pelo procedimento Benjamini-Hochberg (controle de FDR)."""
    p = np.asarray(p_valores, dtype=float)
    m = len(p)
    if m == 0:
        return p
    ordem = np.argsort(p)
    ranks = np.arange(1, m + 1, dtype=float)
    adj_ord = p[ordem] * m / ranks
    adj_ord = np.minimum.accumulate(adj_ord[::-1])[::-1]
    adj_ord = np.clip(adj_ord, 0.0, 1.0)
    adj = np.empty(m, dtype=float)
    adj[ordem] = adj_ord
    return adj


def calcular_tabela_frequencias(
    contagens_por_dezena: Dict[int, int],
    n_concursos: int,
    alpha: float = 0.05,
) -> pd.DataFrame:
    """
    Calcula a tabela estatística completa das 60 dezenas a partir de um dicionário
    {dezena (1..60): aparições} e do total de concursos N.
    """
    if n_concursos <= 0:
        raise ValueError("n_concursos deve ser positivo.")

    esperado = n_concursos * P_TEORICA
    sd_marginal = math.sqrt(n_concursos * P_TEORICA * (1.0 - P_TEORICA))

    linhas = []
    for d in range(1, UNIVERSO + 1):
        c = int(contagens_por_dezena.get(d, 0))
        freq_pct = c / n_concursos * 100.0
        desvio_abs = c - esperado
        desvio_pct = (desvio_abs / esperado) * 100.0
        z_score = desvio_abs / sd_marginal if sd_marginal > 0 else 0.0
        ci_lo, ci_hi = _wilson_ci(c, n_concursos, alpha=alpha)
        p_binom = float(stats.binomtest(c, n_concursos, P_TEORICA, alternative="two-sided").pvalue)
        linhas.append(
            {
                "dezena": d,
                "aparicoes": c,
                "frequencia_pct": round(freq_pct, 3),
                "esperado": round(esperado, 2),
                "desvio_absoluto": round(desvio_abs, 2),
                "desvio_percentual": round(desvio_pct, 2),
                "z_score": round(z_score, 4),
                "ic95_inf_pct": round(ci_lo * 100.0, 3),
                "ic95_sup_pct": round(ci_hi * 100.0, 3),
                "p_binomial_bilateral": p_binom,
            }
        )

    df = pd.DataFrame(linhas)
    df["p_bonferroni"] = np.minimum(1.0, df["p_binomial_bilateral"] * UNIVERSO)
    df["p_benjamini_hochberg"] = benjamini_hochberg(df["p_binomial_bilateral"].to_numpy())
    df["significativo_bonf_5pct"] = df["p_bonferroni"] < alpha
    df["significativo_bh_5pct"] = df["p_benjamini_hochberg"] < alpha
    df["ranking"] = df["aparicoes"].rank(method="min", ascending=False).astype(int)
    df = df.sort_values(["aparicoes", "dezena"], ascending=[False, True]).reset_index(drop=True)
    return df


def extrair_contagens_de_historico(df_hist: pd.DataFrame) -> Tuple[Dict[int, int], int]:
    """Extrai o dicionário {dezena: aparições} e N a partir de um DataFrame concurso a concurso."""
    dezenas_cols = ["d1", "d2", "d3", "d4", "d5", "d6"]
    n = len(df_hist)
    if n == 0:
        return {d: 0 for d in range(1, 61)}, 0
    vals = df_hist[dezenas_cols].to_numpy().ravel()
    vc = pd.Series(vals).value_counts()
    return {d: int(vc.get(d, 0)) for d in range(1, 61)}, n


def teste_qui_quadrado_sem_reposicao(
    contagens_por_dezena: Dict[int, int],
    n_concursos: int,
) -> Dict[str, float]:
    """
    Executa o teste global de uniformidade respeitando a amostragem de 6 dezenas
    SEM reposição em cada concurso.

    Sob H0 (sorteio uniforme 6-em-60 independente entre concursos):
    - E[C_i] = N * p, com p = 6/60 = 0.1
    - Var(C_i) = N * p * (1 - p)
    - Cov(C_i, C_j) = -Var(C_i) / 59
    Logo a estatística quadrática padronizada com distribuição assintótica chi2(59) é:
      Q = (59 / (60 * (1 - p))) * sum((C_i - E_i)^2 / E_i)
    Também retorna o chi2 ingênuo (sem correção) para contraste metodológico.
    """
    counts = np.array([contagens_por_dezena.get(d, 0) for d in range(1, 61)], dtype=float)
    esperado = n_concursos * P_TEORICA
    chi2_ingenuo = float(np.sum((counts - esperado) ** 2 / esperado))
    fator_correcao = (UNIVERSO - 1) / (UNIVERSO * (1.0 - P_TEORICA))  # 59 / 54
    q_corrigido = chi2_ingenuo * fator_correcao

    gl = UNIVERSO - 1  # 59
    p_ingenuo = float(1.0 - stats.chi2.cdf(chi2_ingenuo, df=gl))
    p_corrigido = float(1.0 - stats.chi2.cdf(q_corrigido, df=gl))

    return {
        "n_concursos": int(n_concursos),
        "graus_liberdade": gl,
        "fator_correcao_sem_reposicao": round(fator_correcao, 6),
        "chi2_ingenuo": round(chi2_ingenuo, 4),
        "p_valor_ingenuo": p_ingenuo,
        "q_corrigido": round(q_corrigido, 4),
        "p_valor_corrigido": p_corrigido,
        "max_aparicoes": int(counts.max()),
        "min_aparicoes": int(counts.min()),
        "amplitude_observada": int(counts.max() - counts.min()),
    }


def _sortear_lote_exato(n_sorteios: int, rng: np.random.Generator) -> np.ndarray:
    """Sorteia exatamente n_sorteios combinações uniformes de 6 dezenas distintas em [0, 59]."""
    out = np.empty((n_sorteios, 6), dtype=np.int8)
    preenchidos = 0
    while preenchidos < n_sorteios:
        falta = n_sorteios - preenchidos
        lote = int(falta * 1.35) + 64
        cand = rng.integers(0, UNIVERSO, size=(lote, 6), dtype=np.int8)
        cand.sort(axis=1)
        validos = np.all(cand[:, 1:] > cand[:, :-1], axis=1)
        bons = cand[validos]
        pegar = min(falta, len(bons))
        out[preenchidos : preenchidos + pegar] = bons[:pegar]
        preenchidos += pegar
    return out


def simulacao_monte_carlo_uniformidade(
    contagens_por_dezena: Dict[int, int],
    n_concursos: int,
    n_simulacoes: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Simula `n_simulacoes` históricos completos de `n_concursos` sorteios uniformes
    6-em-60 sem reposição, construindo a distribuição nula empírica para:
    - Estatística global Q corrigida;
    - Frequência máxima observada entre as 60 dezenas;
    - Frequência mínima observada entre as 60 dezenas;
    - Amplitude (máximo - mínimo).
    """
    obs = teste_qui_quadrado_sem_reposicao(contagens_por_dezena, n_concursos)
    rng = np.random.default_rng(seed)

    e_val = n_concursos * P_TEORICA
    fator = (UNIVERSO - 1) / (UNIVERSO * (1.0 - P_TEORICA))

    max_sim = np.empty(n_simulacoes, dtype=np.int32)
    min_sim = np.empty(n_simulacoes, dtype=np.int32)
    amp_sim = np.empty(n_simulacoes, dtype=np.int32)
    q_sim = np.empty(n_simulacoes, dtype=np.float64)

    # Processa em blocos para manter baixo uso de memória
    bloco = max(1, min(200, 600_000 // max(1, n_concursos)))
    for inicio in range(0, n_simulacoes, bloco):
        k = min(bloco, n_simulacoes - inicio)
        sorteios = _sortear_lote_exato(k * n_concursos, rng).reshape(k, n_concursos * 6)
        offsets = (np.arange(k, dtype=np.int32) * UNIVERSO)[:, None]
        flat = (sorteios.astype(np.int32) + offsets).ravel()
        cont = np.bincount(flat, minlength=k * UNIVERSO).reshape(k, UNIVERSO)

        mx = cont.max(axis=1)
        mn = cont.min(axis=1)
        max_sim[inicio : inicio + k] = mx
        min_sim[inicio : inicio + k] = mn
        amp_sim[inicio : inicio + k] = mx - mn
        q_sim[inicio : inicio + k] = fator * np.sum((cont - e_val) ** 2 / e_val, axis=1)

    p_emp_q = float((np.sum(q_sim >= obs["q_corrigido"]) + 1) / (n_simulacoes + 1))
    p_emp_max = float((np.sum(max_sim >= obs["max_aparicoes"]) + 1) / (n_simulacoes + 1))
    p_emp_min = float((np.sum(min_sim <= obs["min_aparicoes"]) + 1) / (n_simulacoes + 1))
    p_emp_amp = float((np.sum(amp_sim >= obs["amplitude_observada"]) + 1) / (n_simulacoes + 1))

    return {
        "n_simulacoes": int(n_simulacoes),
        "seed": int(seed),
        "observado": obs,
        "p_empirico_q": p_emp_q,
        "p_empirico_max": p_emp_max,
        "p_empirico_min": p_emp_min,
        "p_empirico_amplitude": p_emp_amp,
        "resumo_nulo_amplitude": {
            "media": round(float(amp_sim.mean()), 2),
            "mediana": float(np.median(amp_sim)),
            "p95": float(np.percentile(amp_sim, 95)),
            "p99": float(np.percentile(amp_sim, 99)),
        },
        "resumo_nulo_q": {
            "media": round(float(q_sim.mean()), 2),
            "variancia": round(float(q_sim.var()), 2),
            "p95": round(float(np.percentile(q_sim, 95)), 2),
            "p99": round(float(np.percentile(q_sim, 99)), 2),
        },
        "distribuicoes": {
            "amplitude": amp_sim,
            "q_corrigido": q_sim,
            "max": max_sim,
            "min": min_sim,
        },
    }


def analise_temporal_janelas(df_hist: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """
    Calcula tabelas de frequência para múltiplas janelas pré-especificadas:
    - Histórico completo
    - Últimos 20 anos, 10 anos, 5 anos, 3 anos, 12 meses, 6 meses
    - Últimos 100 concursos
    Requer base concurso a concurso com coluna `data` válida.
    """
    if len(df_hist) < 20:
        return {}

    df = df_hist.copy()
    df["data_dt"] = pd.to_datetime(df["data"], errors="coerce")
    data_ref = df["data_dt"].max()

    cortes = {
        "Histórico completo": df,
        "Últimos 20 anos": df[df["data_dt"] >= data_ref - pd.DateOffset(years=20)],
        "Últimos 10 anos": df[df["data_dt"] >= data_ref - pd.DateOffset(years=10)],
        "Últimos 5 anos": df[df["data_dt"] >= data_ref - pd.DateOffset(years=5)],
        "Últimos 3 anos": df[df["data_dt"] >= data_ref - pd.DateOffset(years=3)],
        "Últimos 12 meses": df[df["data_dt"] >= data_ref - pd.DateOffset(months=12)],
        "Últimos 6 meses": df[df["data_dt"] >= data_ref - pd.DateOffset(months=6)],
        "Últimos 100 concursos": df.tail(100),
    }

    resultados = {}
    for nome, sub in cortes.items():
        if len(sub) >= 10:
            cont, n = extrair_contagens_de_historico(sub)
            resultados[nome] = calcular_tabela_frequencias(cont, n)
    return resultados


def calcular_atrasos_e_intervalos(df_hist: pd.DataFrame) -> pd.DataFrame:
    """Calcula atraso atual, intervalo médio e intervalo máximo entre aparições de cada dezena."""
    if len(df_hist) < 2:
        return pd.DataFrame()

    df = df_hist.sort_values("concurso").reset_index(drop=True)
    dezenas_cols = ["d1", "d2", "d3", "d4", "d5", "d6"]
    ultimo_idx = len(df) - 1

    posicoes: Dict[int, List[int]] = {d: [] for d in range(1, 61)}
    for idx, row in enumerate(df[dezenas_cols].to_numpy()):
        for d in row:
            posicoes[int(d)].append(idx)

    linhas = []
    for d in range(1, 61):
        pos = posicoes[d]
        if not pos:
            linhas.append(
                {
                    "dezena": d,
                    "atraso_atual": len(df),
                    "intervalo_medio": float("nan"),
                    "intervalo_maximo": len(df),
                    "aparicoes": 0,
                }
            )
        else:
            atraso = ultimo_idx - pos[-1]
            diffs = np.diff(pos) if len(pos) > 1 else np.array([float("nan")])
            linhas.append(
                {
                    "dezena": d,
                    "atraso_atual": int(atraso),
                    "intervalo_medio": round(float(np.nanmean(diffs)), 2),
                    "intervalo_maximo": int(np.nanmax(diffs)) if len(pos) > 1 else atraso,
                    "aparicoes": len(pos),
                }
            )
    return pd.DataFrame(linhas).sort_values("atraso_atual", ascending=False).reset_index(drop=True)


def analisar_pares_e_trincas(df_hist: pd.DataFrame, top_n: int = 20) -> Dict[str, pd.DataFrame]:
    """
    Calcula pares e trincas mais frequentes com comparação à frequência esperada
    e p-valor binomial ajustado por Bonferroni (1.770 pares / 34.220 trincas).
    """
    if len(df_hist) < 20:
        return {"pares": pd.DataFrame(), "trincas": pd.DataFrame()}

    n = len(df_hist)
    dezenas_cols = ["d1", "d2", "d3", "d4", "d5", "d6"]
    mat = df_hist[dezenas_cols].to_numpy()

    cnt_pares: Counter = Counter()
    cnt_trincas: Counter = Counter()
    for row in mat:
        r = tuple(sorted(int(x) for x in row))
        cnt_pares.update(itertools.combinations(r, 2))
        cnt_trincas.update(itertools.combinations(r, 3))

    p_par = (6 * 5) / (60 * 59)
    n_pares_tot = math.comb(60, 2)  # 1.770
    esp_par = n * p_par

    linhas_pares = []
    for (a, b), freq in cnt_pares.most_common(top_n):
        pv = float(stats.binomtest(freq, n, p_par, alternative="greater").pvalue)
        linhas_pares.append(
            {
                "par": f"{a:02d} - {b:02d}",
                "aparicoes": freq,
                "esperado": round(esp_par, 2),
                "p_valor_bruto": pv,
                "p_bonferroni_1770": min(1.0, pv * n_pares_tot),
            }
        )

    p_trinca = (6 * 5 * 4) / (60 * 59 * 58)
    n_trincas_tot = math.comb(60, 3)  # 34.220
    esp_trinca = n * p_trinca

    linhas_trincas = []
    for (a, b, c), freq in cnt_trincas.most_common(top_n):
        pv = float(stats.binomtest(freq, n, p_trinca, alternative="greater").pvalue)
        linhas_trincas.append(
            {
                "trinca": f"{a:02d} - {b:02d} - {c:02d}",
                "aparicoes": freq,
                "esperado": round(esp_trinca, 2),
                "p_valor_bruto": pv,
                "p_bonferroni_34220": min(1.0, pv * n_trincas_tot),
            }
        )

    return {"pares": pd.DataFrame(linhas_pares), "trincas": pd.DataFrame(linhas_trincas)}


def analisar_padroes_estruturais(df_hist: pd.DataFrame) -> Dict[str, Any]:
    """
    Analisa pares/ímpares, faixas numéricas, soma das dezenas, repetições entre concursos
    consecutivos e consecutivos no mesmo sorteio, comparando com os valores teóricos exatos.
    """
    if len(df_hist) < 20:
        return {}

    n = len(df_hist)
    dezenas_cols = ["d1", "d2", "d3", "d4", "d5", "d6"]
    mat = df_hist[dezenas_cols].to_numpy()

    # 1. Pares vs ímpares (comparado à hipergeométrica teórica H(60, 30, 6))
    pares_obs = (mat % 2 == 0).sum(axis=1)
    linhas_par = []
    for k in range(7):
        obs_cnt = int(np.sum(pares_obs == k))
        p_teo = math.comb(30, k) * math.comb(30, 6 - k) / math.comb(60, 6)
        linhas_par.append(
            {
                "pares_impares": f"{k}P / {6-k}I",
                "observado": obs_cnt,
                "observado_pct": round(obs_cnt / n * 100.0, 2),
                "teorico_pct": round(p_teo * 100.0, 2),
            }
        )

    # 2. Faixas de 10 (01-10, ..., 51-60)
    vals = mat.ravel()
    faixas = []
    for start in range(1, 61, 10):
        end = start + 9
        cnt = int(np.sum((vals >= start) & (vals <= end)))
        faixas.append(
            {
                "faixa": f"{start:02d}-{end:02d}",
                "aparicoes": cnt,
                "pct": round(cnt / len(vals) * 100.0, 2),
                "teorico_pct": 16.67,
            }
        )

    # 3. Soma das 6 dezenas
    somas = mat.sum(axis=1)
    soma_media_teo = 183.0
    soma_sd_teo = math.sqrt(6 * ((60**2 - 1) / 12.0) * (54.0 / 59.0))

    # 4. Repetições entre concursos consecutivos
    repeticoes = [len(set(mat[i]).intersection(mat[i - 1])) for i in range(1, n)]
    rep_media_obs = float(np.mean(repeticoes)) if repeticoes else 0.0

    # 5. Consecutivos no mesmo sorteio
    mat_sorted = np.sort(mat, axis=1)
    diffs = mat_sorted[:, 1:] - mat_sorted[:, :-1]
    tem_consecutivo_pct = float(np.mean(np.any(diffs == 1, axis=1)) * 100.0)
    p_tem_consec_teo = (1.0 - math.comb(55, 6) / math.comb(60, 6)) * 100.0

    return {
        "pares_impares": pd.DataFrame(linhas_par),
        "faixas": pd.DataFrame(faixas),
        "soma": {
            "media_observada": round(float(somas.mean()), 2),
            "media_teorica": soma_media_teo,
            "sd_observado": round(float(somas.std(ddof=1)), 2),
            "sd_teorico": round(soma_sd_teo, 2),
            "minimo": int(somas.min()),
            "maximo": int(somas.max()),
        },
        "repeticao_consecutivos": {
            "media_observada": round(rep_media_obs, 4),
            "media_teorica": 0.60,
        },
        "numeros_consecutivos_no_sorteio": {
            "pct_sorteios_com_consecutivo_obs": round(tem_consecutivo_pct, 2),
            "pct_sorteios_com_consecutivo_teo": round(p_tem_consec_teo, 2),
        },
    }
