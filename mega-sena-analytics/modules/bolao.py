"""
Módulo de planejamento financeiro, regras oficiais do Bolão CAIXA, gestão de
participantes/cotas e exportação de relatórios (CSV e PDF).

Referência oficial das regras (pesquisa_previa_mega_sena_2026.md / Portal Loterias CAIXA):
- Aposta simples (6 dezenas): R$ 6,00;
- Bolão oficial CAIXA para 6 dezenas:
  * Mínimo do bolão: R$ 18,00 | Máximo do bolão: R$ 60,00;
  * Cota mínima: R$ 7,00;
  * Quantidade de cotas: 2 a 8;
  * Máximo de 10 apostas por recibo de bolão;
  * Todas as apostas de um mesmo recibo devem ter a MESMA quantidade de dezenas;
  * Tarifa de serviço adicional: até 35% sobre o valor da cota quando adquirido em bolões
    organizados por lotéricas ou no canal online da CAIXA (0% quando montado e registrado
    pelo próprio grupo no balcão da lotérica sem taxa de organização — confirmar no caixa).
"""

from __future__ import annotations

import math
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

from modules.combinatoria import formatar_aposta, metricas_cobertura_carteira
from modules.probabilidades import PRECO_APOSTA_SIMPLES_PADRAO, preco_aposta

# Limites operacionais oficiais do Bolão CAIXA por quantidade de dezenas
# (Fonte: Portal Loterias CAIXA — tabela oficial do Bolão Mega-Sena, verificada em 29/12/2026)
# Campos: min/max cotas, aposta(s) por recibo, valor mínimo da cota,
# valor mínimo e máximo do bolão.
REGRAS_BOLAO_CAIXA: Dict[int, Dict[str, Any]] = {
    6:  {"min_cotas": 2, "max_cotas": 8,   "max_apostas_recibo": 10, "min_bolao": 18.00,    "max_bolao": 60.00,     "min_cota": 7.00},
    7:  {"min_cotas": 2, "max_cotas": 50,  "max_apostas_recibo": 10, "min_bolao": 42.00,    "max_bolao": 420.00,    "min_cota": 8.00},
    8:  {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 168.00,   "max_bolao": 1680.00,   "min_cota": 8.00},
    9:  {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 504.00,   "max_bolao": 5040.00,   "min_cota": 8.00},
    10: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 1260.00,  "max_bolao": 12600.00,  "min_cota": 12.60},
    11: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 2772.00,  "max_bolao": 27720.00,  "min_cota": 27.72},
    12: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 5544.00,  "max_bolao": 55440.00,  "min_cota": 55.44},
    13: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 10296.00, "max_bolao": 102960.00, "min_cota": 102.96},
    14: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 18018.00, "max_bolao": 180180.00, "min_cota": 180.18},
    15: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 30030.00, "max_bolao": 300300.00, "min_cota": 300.30},
    16: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 48048.00, "max_bolao": 480480.00, "min_cota": 480.48},
    17: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 74256.00, "max_bolao": 742560.00, "min_cota": 742.56},
    18: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 111384.00,"max_bolao": 1113840.00,"min_cota": 1113.84},
    19: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 162792.00,"max_bolao": 1627920.00,"min_cota": 1627.92},
    20: {"min_cotas": 2, "max_cotas": 100, "max_apostas_recibo": 10, "min_bolao": 232560.00,"max_bolao": 2325600.00,"min_cota": 2325.60},
}

MODALIDADES_ORGANIZACAO = {
    "bolao_oficial_caixa": {
        "nome": "1. Bolão Oficial registrado na CAIXA",
        "recomendado": True,
        "comprovante": "Cada participante recebe seu próprio recibo oficial de cota, podendo resgatar sua parte diretamente na CAIXA de forma independente.",
        "restricoes": "Limite de até 10 apostas por recibo; todas as apostas do recibo devem ter a mesma quantidade de dezenas; cota mínima R$ 7,00; respeitar min/máx de cotas por modalidade.",
        "tarifa": "Sem tarifa adicional para bolões organizados pelo próprio grupo no balcão da lotérica (confirmar no caixa); bolões prontos de lotérica/canal online podem ter tarifa de serviço de até 35% sobre o valor da cota.",
    },
    "rateio_informal": {
        "nome": "2. Rateio informal (grupo privado)",
        "recomendado": False,
        "comprovante": "Um único ganhador formal recebe o prêmio integral e reparte entre o grupo por acordo informal.",
        "restricoes": "Prêmio fica juridicamente em nome de quem registrou a aposta; exige alto nível de confiança; não há recibo individual por participante.",
        "tarifa": "Apenas o preço das apostas; sem tarifa de serviço da CAIXA.",
    },
    "apostas_individuais": {
        "nome": "3. Apostas individuais por CPF",
        "recomendado": True,
        "comprovante": "Cada participante registra sua própria aposta no app/site com seu CPF e resgata seu prêmio diretamente.",
        "restricoes": "Cada pessoa precisa de cadastro próprio no canal online; não há divisão formal de cotas — cada um aposta o que quiser.",
        "tarifa": "Sem tarifa de serviço; pagamento via Pix/cartão no app Loterias CAIXA ou loteriasonline.caixa.gov.br.",
    },
}


class ErroAcordoBolao(Exception):
    """Exceção levantada quando a configuração do bolão viola regras ou parâmetros financeiros."""


def calcular_divisao_equalitaria(total: float, qtd_participantes: int) -> List[float]:
    """
    Divide `total` em `qtd_participantes` partes iguais ajustando a sobra nos centavos
    para garantir que a soma seja exatamente igual a `total` (com tol. R$ 0,01).
    """
    if qtd_participantes <= 0:
        raise ValueError("Quantidade de participantes deve ser positiva.")
    total_cents = int(round(total * 100))
    base, resto = divmod(total_cents, qtd_participantes)
    partes = [base / 100.0 for _ in range(qtd_participantes)]
    diff_cents = total_cents - int(round(sum(partes) * 100))
    if diff_cents != 0:
        partes[-1] = round(partes[-1] + diff_cents / 100.0, 2)
    return partes


def calcular_orcamento_disponivel(
    orcamento_total: float,
    reserva_despesas: float = 0.0,
    tarifa_servico_pct: float = 0.0,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> Dict[str, Any]:
    """
    Calcula o orçamento realmente disponível para apostas:
    - Desconta reserva de despesas do orçamento bruto;
    - Considera que a tarifa de serviço incide sobre o valor das cotas:
      o valor facial das apostas é `disponivel / (1 + tarifa)`.
    """
    if orcamento_total < 0:
        raise ValueError("Orçamento total não pode ser negativo.")
    if not (0.0 <= tarifa_servico_pct <= 35.0):
        raise ValueError("Tarifa de serviço deve estar entre 0% e 35% (teto oficial CAIXA).")

    disponivel_bruto = max(0.0, orcamento_total - max(0.0, reserva_despesas))
    fator = 1.0 + (tarifa_servico_pct / 100.0)
    disponivel_facial = round(disponivel_bruto / fator, 2)
    tarifa_estimado = round(disponivel_bruto - disponivel_facial, 2)

    return {
        "orcamento_total": round(orcamento_total, 2),
        "reserva_despesas": round(max(0.0, reserva_despesas), 2),
        "tarifa_servico_pct": tarifa_servico_pct,
        "orcamento_apos_reserva": round(disponivel_bruto, 2),
        "disponivel_valor_facial_apostas": disponivel_facial,
        "tarifa_servico_estimado": tarifa_estimado,
        "qtd_apostas_simples_max": int(disponivel_facial // preco_aposta(6, preco_simples)),
    }


def planejar_recibos_bolao_caixa(
    carteira: Sequence[Sequence[int]],
    n_cotas: int = 2,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
    tarifa_servico_pct: float = 0.0,
) -> Dict[str, Any]:
    """
    Planeja a divisão da carteira em recibos compatíveis com as regras do Bolão CAIXA:
    - Agrupa apostas por quantidade de dezenas;
    - Fatiamento em lotes de até `max_apostas_recibo` (10) apostas por recibo;
    - Todas as apostas do mesmo recibo têm a mesma quantidade de dezenas;
    - Calcula valor facial, valor por cota e valor com tarifa de serviço.
    """
    if n_cotas < 1:
        raise ValueError("Número de cotas deve ser positivo.")
    if not (0.0 <= tarifa_servico_pct <= 35.0):
        raise ValueError("Tarifa de serviço deve estar entre 0% e 35%.")

    apostas = [tuple(sorted(int(d) for d in a)) for a in carteira]
    if not apostas:
        raise ValueError("Carteira vazia não pode ser planejada em recibos.")

    # Agrupa por quantidade de dezenas preservando ordem de geração
    grupos: Dict[int, List[Tuple[int, ...]]] = {}
    for ap in apostas:
        grupos.setdefault(len(ap), []).append(ap)

    fator = 1.0 + (tarifa_servico_pct / 100.0)
    linhas = []
    recibo_idx = 0
    total_facial = 0.0
    total_tarifa = 0.0

    for n_dez in sorted(grupos.keys(), reverse=True):
        regra = REGRAS_BOLAO_CAIXA.get(n_dez)
        max_por_recibo = regra["max_apostas_recibo"] if regra else 10
        preco_un = preco_aposta(n_dez, preco_simples)
        lote = grupos[n_dez]

        for ini in range(0, len(lote), max_por_recibo):
            sub = lote[ini : ini + max_por_recibo]
            recibo_idx += 1
            val_facial = round(len(sub) * preco_un, 2)
            total_facial = round(total_facial + val_facial, 2)
            val_cota_facial = round(val_facial / n_cotas, 2)
            val_cota_tarifa = round(val_cota_facial * fator, 2)
            val_total_tarifa = round(val_facial * fator, 2)
            tarifa_recibo = round(val_total_tarifa - val_facial, 2)
            total_tarifa = round(total_tarifa + tarifa_recibo, 2)

            atende_caixa = True
            alertas = []
            if regra is not None:
                if not (regra["min_cotas"] <= n_cotas <= regra["max_cotas"]):
                    atende_caixa = False
                    alertas.append(
                        f"Cotas ({n_cotas}) fora de {regra['min_cotas']}–{regra['max_cotas']} para {n_dez} dezenas."
                    )
                if val_facial < regra["min_bolao"] - 1e-9:
                    atende_caixa = False
                    alertas.append(f"Valor facial R$ {val_facial:.2f} < mínimo R$ {regra['min_bolao']:.2f}.")
                if regra.get("max_bolao") is not None and val_facial > regra["max_bolao"] + 1e-9:
                    atende_caixa = False
                    alertas.append(f"Valor facial excede máximo R$ {regra['max_bolao']:,.2f}.")
                if val_cota_facial < regra["min_cota"] - 1e-9:
                    atende_caixa = False
                    alertas.append(f"Cota R$ {val_cota_facial:.2f} < mínima R$ {regra['min_cota']:.2f}.")

            linhas.append(
                {
                    "recibo": f"Bolão {recibo_idx}",
                    "dezenas_por_jogo": n_dez,
                    "n_apostas": len(sub),
                    "apostas": " | ".join(formatar_aposta(a) for a in sub),
                    "valor_unitario": preco_un,
                    "valor_facial": val_facial,
                    "n_cotas": n_cotas,
                    "valor_cota_facial": val_cota_facial,
                    "tarifa_pct": tarifa_servico_pct,
                    "valor_cota_com_tarifa": val_cota_tarifa,
                    "valor_total_com_tarifa": val_total_tarifa,
                    "atende_regras_caixa": atende_caixa,
                    "alertas": "; ".join(alertas),
                }
            )

    df_recibos = pd.DataFrame(linhas)
    return {
        "recibos": df_recibos,
        "n_recibos": recibo_idx,
        "n_cotas": n_cotas,
        "tarifa_servico_pct": tarifa_servico_pct,
        "total_facial": total_facial,
        "total_com_tarifa": round(total_facial * fator, 2),
        "tarifa_total": round(total_facial * (fator - 1.0), 2),
        "valor_por_cota_facial": round(total_facial / n_cotas, 2),
        "valor_por_cota_com_tarifa": round((total_facial * fator) / n_cotas, 2),
        "todos_atendem_caixa": bool(df_recibos["atende_regras_caixa"].all()) if not df_recibos.empty else False,
        "observacao": (
            "Cada recibo de Bolão CAIXA aceita no máximo 10 apostas com a MESMA quantidade de "
            "dezenas. Para carteiras com modalidades mistas, são emitidos recibos separados por "
            "modalidade. O número de cotas deve respeitar o mínimo/máximo de cada modalidade."
        ),
    }


def montar_tabela_participantes(
    participantes: List[Dict[str, Any]],
    custo_total_bolao: float,
    premio_simulado_sena: float = 0.0,
    premio_simulado_quina: float = 0.0,
    premio_simulado_quadra: float = 0.0,
    aliquota_ir: float = 0.27,
) -> pd.DataFrame:
    """
    Monta a tabela de participantes/cotas e o rateio proporcional de prêmios.

    `participantes`: lista de dicts com chaves `nome`, `contribuicao` e `cotas`.
    O rateio de cada prêmio é proporcional à participação de cada pessoa
    (cotas / total de cotas), aplicado sobre o valor líquido de IR quando configurado.
    """
    if not participantes:
        raise ErroAcordoBolao("Lista de participantes vazia.")

    linhas = []
    total_cotas = 0
    total_contrib = 0.0
    for p in participantes:
        nome = str(p.get("nome", "")).strip() or "Participante"
        contrib = float(p.get("contribuicao", 0.0))
        cotas = int(p.get("cotas", 1))
        if cotas < 1:
            raise ErroAcordoBolao(f"Cotas inválidas para {nome}.")
        linhas.append({"nome": nome, "contribuicao": contrib, "cotas": cotas})
        total_cotas += cotas
        total_contrib += contrib

    if total_cotas <= 0 or total_contrib <= 0:
        raise ErroAcordoBolao("Total de cotas ou contribuições deve ser positivo.")

    # Rateio de prêmios líquidos por cenário
    def _rateio(premio_bruto: float) -> List[float]:
        if premio_bruto <= 0:
            return [0.0] * len(linhas)
        liquido = premio_bruto * (1.0 - aliquota_ir)
        props = [c / total_cotas for c in [l["cotas"] for l in linhas]]
        vals = [round(liquido * pr, 2) for pr in props]
        # Ajuste de centavos
        diff = round(liquido - sum(vals), 2)
        if abs(diff) >= 0.005:
            vals[-1] = round(vals[-1] + diff, 2)
        return vals

    r_sena = _rateio(premio_simulado_sena)
    r_quina = _rateio(premio_simulado_quina)
    r_quadra = _rateio(premio_simulado_quadra)

    out = []
    for i, l in enumerate(linhas):
        pct = l["cotas"] / total_cotas * 100.0
        out.append(
            {
                "Participante": l["nome"],
                "Contribuição (R$)": round(l["contribuicao"], 2),
                "Cotas": l["cotas"],
                "% Participação": round(pct, 2),
                "Custo rateado (R$)": round(custo_total_bolao * pct / 100.0, 2),
                "Rateio Sena líq. (R$)": r_sena[i],
                "Rateio Quina líq. (R$)": r_quina[i],
                "Rateio Quadra líq. (R$)": r_quadra[i],
            }
        )

    return pd.DataFrame(out)


def exportar_apostas_csv(
    carteira: Sequence[Sequence[int]],
    caminho: Path,
    estrategia: str = "",
    seed: int = 42,
    preco_simples: float = PRECO_APOSTA_SIMPLES_PADRAO,
) -> Path:
    """Exporta a carteira de apostas para CSV com dezenas, custo e combinações."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas = []
    for i, ap in enumerate(carteira, start=1):
        n = len(ap)
        linhas.append(
            {
                "jogo": i,
                "dezenas": formatar_aposta(ap),
                "n_dezenas": n,
                "combinacoes_simples": math.comb(n, 6),
                "custo": preco_aposta(n, preco_simples),
            }
        )
    df = pd.DataFrame(linhas)
    if estrategia:
        df.insert(0, "estrategia", estrategia)
    df.insert(0, "seed", seed)
    df.to_csv(caminho, index=False, encoding="utf-8")
    return caminho


def gerar_relatorio_estatistico_pdf(
    caminho_pdf: Path,
    df_freq: pd.DataFrame,
    teste_global: Dict[str, Any],
    mc_uniformidade: Dict[str, Any],
    recomendacao: Dict[str, Any],
    df_estrategias: pd.DataFrame,
    df_sim_carteiras: pd.DataFrame,
    plano_recibos: Dict[str, Any],
    metadata: Dict[str, Any],
) -> Path:
    """
    Gera o relatório estatístico completo em PDF (ReportLab) cobrindo:
    testes de uniformidade, top frequentes/atrasadas, modalidades, cenários A–F,
    comparação de estratégias, simulação Monte Carlo e plano de recibos CAIXA.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    caminho_pdf = Path(caminho_pdf)
    caminho_pdf.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle("titulo", parent=styles["Title"], fontSize=16, spaceAfter=6)
    h2_style = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9, leading=12)
    small_style = ParagraphStyle("small", parent=styles["BodyText"], fontSize=8, leading=10)
    alerta_style = ParagraphStyle(
        "alerta", parent=styles["BodyText"], fontSize=9, leading=12,
        textColor=colors.HexColor("#8a4b00"), backColor=colors.HexColor("#FFF4E0"),
        borderPadding=6,
    )

    def _estilo_tabela() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )

    elems: List[Any] = []
    elems.append(Paragraph("Mega-Sena Analytics &amp; Bolão Optimizer", titulo_style))
    elems.append(
        Paragraph(
            f"<b>Relatório Estatístico, Combinatório e Financeiro</b> — Gerado em "
            f"{datetime.now().strftime('%d/%m/%Y %H:%M')} | Base: {metadata.get('modo_base', 'N/A')} | "
            f"Concursos analisados: {teste_global['n_concursos']:,}".replace(",", "."),
            body_style,
        )
    )
    elems.append(
        Paragraph(
            "<b>Nota de rigor científico:</b> Frequências históricas descrevem o passado e NÃO alteram a "
            "probabilidade futura de sorteios justos (10% por dezena em cada concurso). Nenhuma estratégia "
            "baseada em dezenas quentes, frias ou atrasadas oferece vantagem matemática comprovada sobre "
            "o mesmo número de combinações simples distintas.",
            alerta_style,
        )
    )

    # 1. Testes de uniformidade
    elems.append(Paragraph("1. Testes Estatísticos de Uniformidade (Amostragem 6-em-60 sem Reposição)", h2_style))
    elems.append(
        Paragraph(
            f"Em {teste_global['n_concursos']:,} concursos, cada dezena tem frequência esperada de "
            f"<b>{teste_global['n_concursos']*0.1:.1f}</b> aparições. O extremo superior observado foi "
            f"<b>{teste_global['max_aparicoes']}</b> e o inferior <b>{teste_global['min_aparicoes']}</b>, "
            f"resultando em amplitude de <b>{teste_global['amplitude_observada']}</b> aparições."
            .replace(",", "."),
            body_style,
        )
    )
    tab_testes = [
        ["Teste / Métrica", "Valor Observado", "p-valor / Referência Nula"],
        [
            "Qui-quadrado ingênuo (ignora sem reposição)",
            f"{teste_global['chi2_ingenuo']:.4f} (gl=59)",
            f"p = {teste_global['p_valor_ingenuo']:.5f}",
        ],
        [
            "Qui-quadrado corrigido sem reposição (Q = 59/54 × χ²)",
            f"{teste_global['q_corrigido']:.4f} (gl=59)",
            f"p = {teste_global['p_valor_corrigido']:.5f}",
        ],
        [
            f"Monte Carlo global ({mc_uniformidade['n_simulacoes']:,} históricos)".replace(",", "."),
            f"Amplitude = {teste_global['amplitude_observada']}",
            f"p empírico(Q) = {mc_uniformidade['p_empirico_q']:.5f} | p(amp) = {mc_uniformidade['p_empirico_amplitude']:.5f}",
        ],
    ]
    t1 = Table(tab_testes, colWidths=[7.5 * cm, 4.5 * cm, 5 * cm])
    t1.setStyle(_estilo_tabela())
    elems.append(t1)
    elems.append(Spacer(1, 6))

    # 2. Frequências — top e rodapé
    elems.append(Paragraph("2. Dezanas Mais Frequentes e Menos Frequentes", h2_style))
    df_ord = df_freq.sort_values("aparicoes", ascending=False)
    cols_freq = ["dezena", "aparicoes", "frequencia_pct", "z_score", "p_binomial_bilateral"]
    if "ranking" in df_freq.columns:
        cols_freq = ["ranking"] + cols_freq
    top = df_ord.head(10)[cols_freq]
    bot = df_ord.tail(10)[cols_freq]

    def _tabela_freq(df_sub: pd.DataFrame, titulo: str):
        elems.append(Paragraph(titulo, small_style))
        dados = [["#", "Dezena", "Aparições", "Freq.%", "Z", "p bilateral"]]
        for _, r in df_sub.iterrows():
            dados.append(
                [
                    str(int(r["ranking"])),
                    f"{int(r['dezena']):02d}",
                    str(int(r["aparicoes"])),
                    f"{r['frequencia_pct']:.2f}",
                    f"{r['z_score']:+.2f}",
                    f"{r['p_binomial_bilateral']:.4f}",
                ]
            )
        t = Table(dados, colWidths=[1 * cm, 1.6 * cm, 1.8 * cm, 1.8 * cm, 1.6 * cm, 2.4 * cm])
        t.setStyle(_estilo_tabela())
        elems.append(t)
        elems.append(Spacer(1, 4))

    _tabela_freq(top, "Top 10 mais frequentes (histórico completo):")
    _tabela_freq(bot.iloc[::-1], "Top 10 menos frequentes (histórico completo):")

    # 3. Comparação de estratégias
    elems.append(Paragraph("3. Comparação das 6 Estratégias em Igualdade de Condições", h2_style))
    if not df_estrategias.empty:
        cols = [
            "estrategia", "qtd_jogos", "combinacoes_unicas", "dezenas_cobertas",
            "cobertura_dezenas_pct", "pares_unicos", "sobreposicao_media",
            "sobreposicao_maxima", "p_sena",
        ]
        dados_est = [["Estratégia", "Jogos", "Comb. únicas", "Dezenas", "Cob.%", "Pares", "Sobrep. méd.", "Sobrep. máx.", "P(Sena)"]]
        for _, r in df_estrategias.iterrows():
            dados_est.append(
                [
                    str(r["estrategia"])[:38],
                    str(int(r["qtd_jogos"])),
                    str(int(r["combinacoes_unicas"])),
                    str(int(r["dezenas_cobertas"])),
                    f"{r['cobertura_dezenas_pct']:.1f}",
                    str(int(r["pares_unicos"])),
                    f"{r['sobreposicao_media']:.2f}",
                    str(int(r["sobreposicao_maxima"])),
                    f"{r['p_sena']:.3e}",
                ]
            )
        t3 = Table(dados_est, colWidths=[5.4 * cm, 1.4 * cm, 1.8 * cm, 1.4 * cm, 1.4 * cm, 1.3 * cm, 1.7 * cm, 1.7 * cm, 1.7 * cm])
        t3.setStyle(_estilo_tabela())
        elems.append(t3)
        elems.append(Spacer(1, 4))
        elems.append(
            Paragraph(
                "<b>Conclusão:</b> em igualdade de orçamento e plano de modalidades, todas as estratégias "
                "apresentam exatamente a mesma probabilidade de Sena (proporcional ao número de combinações "
                "simples únicas). As diferenças observadas limitam-se à cobertura de dezenas/pares e à "
                "sobreposição entre apostas — métricas descritivas, não preditivas.",
                body_style,
            )
        )

    # 4. Simulação Monte Carlo
    elems.append(Paragraph("4. Simulação Monte Carlo das Carteiras (>= 100.000 Sorteios)", h2_style))
    if not df_sim_carteiras.empty:
        dados_sim = [["Carteira", "Jogos", "Comb.", "P(>=1 Qd)%", "Média Qd (Sim)", "Média Qd (Exata)"]]
        for _, r in df_sim_carteiras.iterrows():
            dados_sim.append(
                [
                    str(r["Carteira"])[:34],
                    str(int(r["Jogos"])),
                    str(int(r["Comb. únicas"])),
                    f"{r['P(>=1 Quadra) sim (%)']:.3f}%",
                    f"{r['Média Quadras/sorteio (sim)']:.5f}",
                    f"{r['Média Quadras/sorteio (exata)']:.5f}",
                ]
            )
        t4 = Table(dados_sim, colWidths=[6.2 * cm, 1.4 * cm, 1.6 * cm, 2.6 * cm, 2.8 * cm, 2.8 * cm])
        t4.setStyle(_estilo_tabela())
        elems.append(t4)
        elems.append(Spacer(1, 6))

    # 5. Plano de recibos
    elems.append(Paragraph("5. Plano de Registro Oficial no Bolão CAIXA", h2_style))
    df_recibos = plano_recibos.get("recibos")
    if df_recibos is not None and not df_recibos.empty:
        dados_rec = [["Recibo", "Dez.", "Apostas", "Valor facial", "Cotas", "Cota facial", "Cota c/ tarifa", "OK CAIXA"]]
        for _, r in df_recibos.iterrows():
            dados_rec.append(
                [
                    str(r["recibo"]),
                    str(int(r["dezenas_por_jogo"])),
                    str(int(r["n_apostas"])),
                    f"R$ {r['valor_facial']:.2f}",
                    str(int(r["n_cotas"])),
                    f"R$ {r['valor_cota_facial']:.2f}",
                    f"R$ {r['valor_cota_com_tarifa']:.2f}",
                    "Sim" if r["atende_regras_caixa"] else "Não",
                ]
            )
        t5 = Table(dados_rec, colWidths=[1.8 * cm, 1 * cm, 1.4 * cm, 2.2 * cm, 1.2 * cm, 2 * cm, 2 * cm, 1.6 * cm])
        t5.setStyle(_estilo_tabela())
        elems.append(t5)
        elems.append(Spacer(1, 4))
        elems.append(
            Paragraph(
                f"Total facial: <b>R$ {plano_recibos['total_facial']:.2f}</b> | "
                f"Total com tarifa ({plano_recibos['tarifa_servico_pct']:.0f}%): "
                f"<b>R$ {plano_recibos['total_com_tarifa']:.2f}</b> | "
                f"Valor por cota (facial): <b>R$ {plano_recibos['valor_por_cota_facial']:.2f}</b>.",
                body_style,
            )
        )

    # 6. Recomendação
    elems.append(Paragraph("6. Recomendação de Composição", h2_style))
    rec = recomendacao.get("explicacao", {})
    if rec:
        elems.append(
            Paragraph(
                f"<b>Cenário recomendado:</b> {rec.get('recomendacao_principal', 'N/A')} "
                f"(código {rec.get('codigo_recomendado', '—')}) — custo R$ "
                f"{rec.get('custo_recomendado', 0):,.2f} (~R$ {rec.get('custo_por_pessoa_recomendado', 0):,.2f} por pessoa)"
                .replace(",", "."),
                body_style,
            )
        )
        for ponto in rec.get("pontos_chave", []):
            elems.append(Paragraph(f"• {ponto}", small_style))

    elems.append(Spacer(1, 10))
    elems.append(
        Paragraph(
            "Documento gerado automaticamente por mega-sena-analytics. Valores probabilísticos são "
            "exatos e independem de resultados passados. Aposte com responsabilidade.",
            small_style,
        )
    )

    doc = SimpleDocTemplate(str(caminho_pdf), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm)
    doc.build(elems)
    return caminho_pdf
