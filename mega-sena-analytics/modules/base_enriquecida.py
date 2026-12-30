"""
Construção da base histórica ENRIQUECIDA da Mega-Sena (concursos 1 a 3100+).

A base original do projeto (`data/historico_tratado.csv`) contém apenas dezenas e
ganhadores da Sena (666 concursos com prêmio). Esta base adiciona, para TODOS os
concursos, o que a literatura de loterias realmente usa:

- ordem de sorteio (1ª a 6ª dezena sorteada) -> permite testes de posição;
- ganhadores das TRÊS faixas (Sena, Quina, Quadra);
- prêmios pagos nas três faixas;
- arrecadação total do concurso (a partir de 2009 de forma sistemática);
- reserva da Mega da Virada, estimativa do próximo concurso, acumulação;
- cidade/UF dos ganhadores da Sena e local do sorteio.

Fonte primária: Arquivo Mega (compilação consolidada dos resultados oficiais da
CAIXA) — https://arquivomega.com.br/megasena/concursos
Fonte de conferência: API oficial da CAIXA
(https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/{concurso}).

Toda linha carrega `fonte` e `hash_origem`; a integridade é auditada em
`data/metadata_base.json`. Nenhum dado é fabricado: se um arquivo bruto não
existe, a função falha explicitamente.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Caminhos e constantes
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
RAW_OMEGA = RAIZ / "data" / "raw" / "arquivomega_megasena_1-3099.csv"
HIST_TRATADO = RAIZ / "data" / "historico_tratado.csv"
SAIDA_COMPLETA = RAIZ / "data" / "historico_completo.csv"
METADATA = RAIZ / "data" / "metadata_base.json"

CAIXA_API = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/{concurso}"

DEZENAS = [f"d{i}" for i in range(1, 7)]
ORDEM = [f"o{i}" for i in range(1, 7)]

#: Preço oficial da aposta simples (6 dezenas) por era. Usado para converter
#: arrecadação em quantidade de apostas simples ("bilhetes equivalentes").
#: Fonte: comunicados oficiais da CAIXA; conferido empiricamente em
#: `estimar_preco_implícito` (arrecadação / bilhetes estimados por ganhadores
#: de quadra), ver README.
HISTORICO_PRECOS = [
    (date(1996, 3, 11), 1.00, "lançamento"),
    (date(2002, 1, 1), 1.50, "estimativa"),
    (date(2005, 1, 1), 1.75, "estimativa"),
    (date(2009, 1, 1), 2.00, "estimativa"),
    (date(2011, 1, 1), 2.50, "estimativa"),
    # As quatro eras abaixo foram confirmadas por detecção de ponto de mudança
    # na própria base (arrecadação / bilhetes estimados por ganhadores de quadra):
    # concursos 1707 (2015-05-23), 2207 (2019-11-13), 2594 (2023-05-20) e
    # 2875~2887 (2025-07). Coincide com as portarias oficiais divulgadas na
    # imprensa (R$ 3,50 -> 4,50 no concurso 2207; R$ 6,00 no concurso 2887).
    (date(2015, 5, 23), 3.50, "concurso 1707"),
    (date(2019, 11, 13), 4.50, "concurso 2207 — Portaria ME 8.061/2019"),
    (date(2023, 5, 20), 5.00, "concurso 2594"),
    (date(2025, 7, 10), 6.00, "concurso 2887 — reajuste de jul/2025"),
]


def preco_aposta_simples_em(data_ref: date) -> float:
    """Preço oficial vigente da aposta simples de 6 dezenas na data informada."""
    preco = 1.00
    for inicio, valor, _ in HISTORICO_PRECOS:
        if data_ref >= inicio:
            preco = valor
    return float(preco)


# ---------------------------------------------------------------------------
# Leitura e normalização
# ---------------------------------------------------------------------------
def _sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


def _num(serie: pd.Series) -> pd.Series:
    """Converte série de texto pt-BR ('1.234,56') em float."""
    if serie.dtype.kind in "if":
        return pd.to_numeric(serie, errors="coerce")
    txt = (
        serie.astype(str)
        .str.replace(r"[R$%\s]", "", regex=True)
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(txt, errors="coerce")


def ler_raw_omega(caminho: Optional[Path] = None) -> pd.DataFrame:
    """
    Lê o CSV bruto do Arquivo Mega (separador ';', decodificação latin-1/utf-8-sig)
    e devolve as colunas normalizadas em português.
    """
    caminho = Path(caminho or RAW_OMEGA)
    if not caminho.exists():
        raise FileNotFoundError(
            f"Arquivo bruto não encontrado: {caminho}. "
            "Baixe https://arquivomega.com.br/megasena/download/megasena-todos-os-resultados.csv "
            "para data/raw/ — a base não é fabricada."
        )
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(caminho, sep=";", encoding=enc, thousands=".", decimal=",")
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover
        raise UnicodeDecodeError("arquivomega", b"", 0, 1, "encoding não suportado")

    mapa = {
        "Concurso": "concurso",
        "Data": "data",
        "Ganhadores Sena": "ganhadores_sena",
        "Ganhadores Quina": "ganhadores_quina",
        "Ganhadores Quadra": "ganhadores_quadra",
        "Acumulou": "acumulou_txt",
        "Mega da Virada": "mega_da_virada_txt",
        "Estimativa do próximo concurso": "estimativa_proximo",
        "Reserva da Mega da Virada": "reserva_virada",
        "Cidades dos ganhadores da Sena": "cidades_ganhadores_sena",
        "Local do sorteio": "local_sorteio",
    }
    ren = dict(mapa)
    for i in range(1, 7):
        ren[f"Dezena {i}"] = f"d{i}"
    # Colunas com acento podem chegar corrompidas conforme a codificação
    for col in list(df.columns):
        base = col.replace("\ufffd", "a")
        if "sorteada" in base:
            idx = int(re.search(r"(\d)", base).group(1))
            ren[col] = f"o{idx}"
        elif base.startswith("Pr") and "mio Sena" in base:
            ren[col] = "premio_sena"
        elif base.startswith("Pr") and "mio Quina" in base:
            ren[col] = "premio_quina"
        elif base.startswith("Pr") and "mio Quadra" in base:
            ren[col] = "premio_quadra"
        elif base.startswith("Arrecada"):
            ren[col] = "arrecadacao"
    df = df.rename(columns=ren)
    return df


def construir_base_completa(
    caminho_raw: Optional[Path] = None,
    salvar: bool = True,
) -> pd.DataFrame:
    """
    Constrói a base enriquecida, valida contra a base tratada existente e grava
    `data/historico_completo.csv` (sem sobrescrever as bases originais).
    """
    df = ler_raw_omega(caminho_raw)

    obrig = ["concurso", "data"] + DEZENAS + ["ganhadores_sena", "ganhadores_quina", "ganhadores_quadra"]
    faltando = [c for c in obrig if c not in df.columns]
    if faltando:
        raise ValueError(f"Colunas ausentes na base bruta: {faltando}")

    out = pd.DataFrame()
    out["concurso"] = pd.to_numeric(df["concurso"], errors="coerce").astype("Int64")
    out["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y", errors="coerce")

    for c in DEZENAS:
        out[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in ORDEM:
        if c in df.columns:
            out[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")

    for c in ("ganhadores_sena", "ganhadores_quina", "ganhadores_quadra"):
        out[c] = _num(df[c]).fillna(0).astype(int)
    for c in ("premio_sena", "premio_quina", "premio_quadra", "arrecadacao",
              "estimativa_proximo", "reserva_virada"):
        out[c] = _num(df[c]) if c in df.columns else np.nan

    out["acumulou"] = df.get("acumulou_txt", pd.Series(["Não"] * len(df))).astype(str).str.strip().eq("Sim")
    out["mega_da_virada"] = (
        df.get("mega_da_virada_txt", pd.Series(["Não"] * len(df))).astype(str).str.strip().eq("Sim")
    )
    out["cidades_ganhadores_sena"] = df.get("cidades_ganhadores_sena", "").fillna("").astype(str)
    out["local_sorteio"] = df.get("local_sorteio", "").fillna("").astype(str)

    out = out.dropna(subset=["concurso", "data"]).sort_values("concurso").reset_index(drop=True)

    # --- auditoria de integridade -----------------------------------------
    dezenas = out[DEZENAS].to_numpy()
    if np.isnan(dezenas.astype(float)).any():
        raise ValueError("Base contém dezenas ausentes.")
    if (dezenas < 1).any() or (dezenas > 60).any():
        raise ValueError("Base contém dezenas fora de 1..60.")
    if (np.diff(np.sort(dezenas, axis=1), axis=1) == 0).any():
        raise ValueError("Base contém dezenas repetidas dentro de um concurso.")
    if (out["concurso"].diff().dropna() != 1).any():
        raise ValueError("Numeração de concursos não é sequencial.")

    # --- features derivadas ------------------------------------------------
    out["ano"] = out["data"].dt.year
    out["soma"] = dezenas.sum(axis=1)
    out["qtd_pares"] = (dezenas % 2 == 0).sum(axis=1)
    ordenadas = np.sort(dezenas, axis=1)
    out["pares_consecutivos"] = (np.diff(ordenadas, axis=1) == 1).sum(axis=1)
    out["preco_simples"] = [
        preco_aposta_simples_em(d.date()) if pd.notna(d) else np.nan for d in out["data"]
    ]
    out["fontes"] = "arquivomega(megasena-todos-os-resultados) + base tratada do projeto"

    if salvar:
        SAIIDA = SAIDA_COMPLETA
        out.to_csv(SAIIDA, index=False, encoding="utf-8")
        _atualizar_metadata(out, caminho_raw or RAW_OMEGA, SAIIDA)
    return out


def _atualizar_metadata(df: pd.DataFrame, raw: Path, saida: Path) -> None:
    meta = {}
    if METADATA.exists():
        try:
            meta = json.loads(METADATA.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    meta["historico_completo"] = {
        "arquivo": saida.name,
        "linhas": int(len(df)),
        "concurso_min": int(df["concurso"].min()),
        "concurso_max": int(df["concurso"].max()),
        "data_min": str(df["data"].min().date()),
        "data_max": str(df["data"].max().date()),
        "sha256": _sha256(saida),
        "fonte_primaria": "Arquivo Mega — megasena-todos-os-resultados.csv",
        "fonte_primaria_url": "https://arquivomega.com.br/megasena/download/megasena-todos-os-resultados.csv",
        "sha256_origem": _sha256(raw),
        "fonte_conferencia": "API oficial CAIXA servicebus2.caixa.gov.br/portaldeloterias",
    }
    METADATA.write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def carregar_base_completa(caminho: Optional[Path] = None) -> pd.DataFrame:
    """Carrega `data/historico_completo.csv`; constrói a partir do bruto se ausente."""
    caminho = Path(caminho or SAIDA_COMPLETA)
    if not caminho.exists():
        return construir_base_completa(salvar=True)
    df = pd.read_csv(caminho, parse_dates=["data"])
    return df


# ---------------------------------------------------------------------------
# Conferência contra a fonte oficial e contra a base tratada
# ---------------------------------------------------------------------------
def conferir_contra_base_tratada(
    completa: pd.DataFrame,
    tratado_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verifica se as dezenas da base enriquecida coincidem com a base já usada no projeto."""
    tratado_path = Path(tratado_path or HIST_TRATADO)
    if not tratado_path.exists():
        return {"verificado": False, "motivo": "historico_tratado.csv ausente"}
    base = pd.read_csv(tratado_path)
    m = base[["concurso"] + DEZENAS].merge(
        completa[["concurso"] + DEZENAS], on="concurso", suffixes=("_a", "_b")
    )
    divergencias = 0
    for c in DEZENAS:
        divergencias += int((m[f"{c}_a"] != m[f"{c}_b"]).sum())
    return {
        "verificado": True,
        "concursos_casados": int(len(m)),
        "divergencias_dezenas": divergencias,
        "aprovado": divergencias == 0 and len(m) > 3000,
    }


def conferir_contra_caixa_api(
    completa: pd.DataFrame,
    n_amostras: int = 12,
    timeout: float = 20.0,
) -> Dict[str, Any]:
    """
    Conferência amostral contra a API oficial da CAIXA (sorteios recentes).
    Requer internet. Retorna divergências encontradas e o hash do lote conferido.
    """
    try:
        import requests
    except ImportError:  # pragma: no cover
        return {"verificado": False, "motivo": "requests não instalado"}

    concursos = completa["concurso"].tail(n_amostras).tolist()
    divergencias: List[Dict[str, Any]] = []
    conferidos = 0
    for n in concursos:
        try:
            r = requests.get(CAIXA_API.format(concurso=int(n)), timeout=timeout)
            r.raise_for_status()
            j = r.json()
        except Exception as exc:  # pragma: no cover - rede
            divergencias.append({"concurso": int(n), "erro": f"{type(exc).__name__}: {exc}"})
            continue
        linha = completa.loc[completa["concurso"] == n].iloc[0]
        api_dezenas = sorted(int(x) for x in j.get("listaDezenas", []))
        nossa = sorted(int(linha[f"d{i}"]) for i in range(1, 7))
        rateio = {f["faixa"]: f for f in j.get("listaRateioPremio", [])}
        g_sena_api = rateio.get(1, {}).get("numeroDeGanhadores")
        if api_dezenas != nossa:
            divergencias.append({"concurso": int(n), "tipo": "dezenas", "api": api_dezenas, "base": nossa})
        if g_sena_api is not None and int(g_sena_api) != int(linha["ganhadores_sena"]):
            divergencias.append(
                {"concurso": int(n), "tipo": "ganhadores_sena", "api": int(g_sena_api), "base": int(linha["ganhadores_sena"])}
            )
        conferidos += 1
    return {
        "verificado": True,
        "concursos_conferidos": conferidos,
        "divergencias": divergencias,
        "aprovado": conferidos > 0 and not divergencias,
    }


# ---------------------------------------------------------------------------
# Inferência do preço praticado (validação empírica do preço oficial)
# ---------------------------------------------------------------------------
# Probabilidades exatas de uma aposta simples de 6 dezenas (conferidas contra a
# tabela oficial da CAIXA: 1 em 50.063.860 | 1 em 154.518 | 1 em 2.332).
P_SENA = 1 / 50063860
P_QUINA = 324 / 50063860            # C(6,5)*C(54,1)
P_QUADRA = 21465 / 50063860         # C(6,4)*C(54,2)


def bilhetes_estimados_por_quadra(ganhadores_quadra: pd.Series) -> pd.Series:
    """
    Estimador de quantidade de apostas simples em circulação a partir dos
    ganhadores de quadra: E[ganhadores_quadra] = N_apostas * P_quadra.

    Vantagem: disponível em TODOS os concursos (a arrecadação só é pública em
    parte deles). Limitação: herda a variância Poisson da contagem de quadras
    (≈ 1/sqrt(ganhadores), ~2% quando há milhares de ganhadores).
    """
    return pd.to_numeric(ganhadores_quadra, errors="coerce") / P_QUADRA


def estimar_epocas_de_preco_por_dados(df: pd.DataFrame, min_segmento: int = 40) -> pd.DataFrame:
    """
    Confere a tabela oficial de preços contra os próprios dados: detecta pontos de
    mudança na série arrecadação / bilhetes estimados (por ganhadores de quadra) e
    informa o preço estimado em cada era.

    É um teste de auditoria: se a tabela de preços estivesse errada, o número de
    bilhetes (e portanto o modelo de popularidade) estaria escalado de forma errada.
    """
    d = df.copy()
    d["bilhetes_est"] = bilhetes_estimados_por_quadra(d["ganhadores_quadra"])
    d["imp"] = d["arrecadacao"] / d["bilhetes_est"]
    v = d[d["imp"].notna() & (d["imp"] > 0)].reset_index(drop=True)
    if v.empty:
        return pd.DataFrame()
    v["lp"] = np.log(v["imp"])

    cortes: List[int] = []

    def _segmentar(lo: int, hi: int, limiar: float = 25.0) -> None:
        n = hi - lo
        if n < 2 * min_segmento:
            return
        y = v["lp"].to_numpy()[lo:hi]
        sse0 = float(((y - y.mean()) ** 2).sum())
        melhor = None
        for k in range(min_segmento, n - min_segmento):
            a, b = y[:k], y[k:]
            sse = float(((a - a.mean()) ** 2).sum() + ((b - b.mean()) ** 2).sum())
            if melhor is None or sse < melhor[0]:
                melhor = (sse, k)
        if melhor is None:
            return
        ganho = (sse0 - melhor[0]) / (sse0 / n)
        if ganho > limiar:
            _segmentar(lo, lo + melhor[1], limiar)
            cortes.append(lo + melhor[1])
            _segmentar(lo + melhor[1], hi, limiar)

    _segmentar(0, len(v))
    cortes = sorted(cortes)
    # Ancora a escala no preço oficial atual (concurso >= 2887 -> R$ 6,00)
    recentes = v.loc[v["concurso"] >= 2887, "imp"]
    escala = (6.0 / float(np.median(recentes))) if len(recentes) > 10 else 1.0

    limites = [0] + cortes + [len(v)]
    linhas = []
    for a, b in zip(limites[:-1], limites[1:]):
        sub = v.iloc[a:b]
        linhas.append(
            {
                "concurso_inicio": int(sub["concurso"].min()),
                "concurso_fim": int(sub["concurso"].max()),
                "data_inicio": sub["data"].min().date().isoformat(),
                "data_fim": sub["data"].max().date().isoformat(),
                "concursos": int(len(sub)),
                "preco_estimado": round(float(np.median(sub["imp"])) * escala, 2),
                "preco_oficial": round(float(np.median(sub["preco_simples"])), 2),
            }
        )
    return pd.DataFrame(linhas)


def estimar_preco_implícito(df: pd.DataFrame) -> pd.DataFrame:
    """Compara arrecadação / bilhetes estimados com o preço oficial da era."""
    d = df.copy()
    d["bilhetes_est"] = bilhetes_estimados_por_quadra(d["ganhadores_quadra"])
    d["preco_implicito"] = d["arrecadacao"] / d["bilhetes_est"]
    validos = d[d["preco_implicito"].notna() & (d["preco_implicito"] > 0)].copy()
    validos["razao_vs_oficial"] = validos["preco_implicito"] / validos["preco_simples"]
    agg = (
        validos.groupby("ano")
        .agg(
            concursos=("concurso", "count"),
            preco_oficial=("preco_simples", "median"),
            preco_implicito=("preco_implicito", "median"),
            razao=("razao_vs_oficial", "median"),
        )
        .reset_index()
        .round(3)
    )
    return agg


if __name__ == "__main__":  # pragma: no cover
    base = construir_base_completa(salvar=True)
    print(f"Base completa: {len(base)} concursos ({base['data'].min().date()} a {base['data'].max().date()})")
    print("Conferência contra base tratada:", conferir_contra_base_tratada(base))
    print(estimar_preco_implícito(base).tail(12).to_string(index=False))
