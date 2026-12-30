"""
Script reproduzível de linha de comando para executar toda a pipeline analítica,
simulações Monte Carlo (>= 100.000 sorteios) e gerar os entregáveis em `results/`.

Uso:
    python gerar_entregaveis.py
    python gerar_entregaveis.py --atualizar-caixa   # tenta baixar dados oficiais online antes
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from modules.analise_estatistica import (
    calcular_tabela_frequencias,
    extrair_contagens_de_historico,
    simulacao_monte_carlo_uniformidade,
    teste_qui_quadrado_sem_reposicao,
)
from modules.bolao import (
    exportar_apostas_csv,
    gerar_relatorio_estatistico_pdf,
    montar_tabela_participantes,
    planejar_recibos_bolao_caixa,
)
from modules.coleta_dados import (
    atualizar_historico_caixa,
    carregar_dados_projeto,
    inicializar_dados_offline,
    localizar_raiz_projeto,
)
from modules.otimizador import comparar_cenarios_e_recomendar, comparar_todas_estrategias
from modules.probabilidades import PRECO_APOSTA_SIMPLES_PADRAO, tabela_modalidades
from modules.simulador import simular_varias_carteiras


def gerar_entregaveis_analiticos(results_dir: Path, seed: int = 42) -> dict:
    """
    Entregáveis da camada analítica profunda (2026):
    - valor esperado e retorno empírico;
    - modelo de popularidade (seleção consciente) + evidência por faixa;
    - rodas com garantia verificada;
    - bateria de testes de aleatoriedade;
    - auditoria das eras de preço da aposta.
    """
    import json

    from modules import aleatoriedade as aleat
    from modules import premiacao as prem
    from modules import popularidade as pop
    from modules.base_enriquecida import (
        carregar_base_completa,
        estimar_epocas_de_preco_por_dados,
    )
    from modules.roda import tabela_rodas

    base = carregar_base_completa()
    saida: dict = {}

    # Retorno empírico e regras
    prem.tabela_regras().to_csv(results_dir / "regras_premiacao.csv", index=False, encoding="utf-8")
    ret_ano = prem.retorno_empirico_por_ano(base)
    ret_ano.to_csv(results_dir / "retorno_empirico_por_ano.csv", index=False, encoding="utf-8")
    saida["retorno_empirico"] = prem.retorno_empirico_global(base)

    # Valor esperado por tamanho de aposta
    # Duas leituras complementares:
    #  (a) pela REGRA: só o que é distribuído no concurso (pote do fluxo corrente);
    #  (b) EMPÍRICO: prêmios realmente pagos / arrecadação — inclui o efeito do
    #      acumulado, que é o que faz o retorno médio real ser bem maior que (a).
    tip = prem.premios_tipicos_recentes(base)
    arrec = tip["arrecadacao_mediana"] or 5e7
    pools = prem.pools_por_regra(arrec)
    retorno_emp = prem.retorno_empirico_global(base)["retorno_sobre_arrecadacao"]
    linhas = []
    for n_dez in range(6, 15):
        from modules.probabilidades import combinacoes_simples, preco_aposta

        comb = combinacoes_simples(n_dez)
        custo = preco_aposta(n_dez)
        # Potes da regra vigente (não inclui o acumulado de concursos anteriores —
        # é a estimativa conservadora de um concurso regular).
        ev = prem.valor_esperado_aposta(
            pool_sena=pools["pool_sena"],
            pool_quina=pools["pool_quina"],
            pool_quadra=pools["pool_quadra"],
            bilhetes_em_circulacao=arrec / PRECO_APOSTA_SIMPLES_PADRAO,
        )
        linhas.append(
            {
                "dezenas": n_dez,
                "combinacoes_simples": comb,
                "custo": custo,
                "ev_por_combinacao_pela_regra": ev["ev_total"],
                "retorno_pela_regra_pct": ev["retorno_pct"],
                "ev_total_pela_regra": round(ev["ev_total"] * comb, 2),
                "retorno_empirico_pct": round(retorno_emp * 100, 2),
                "ev_total_empirico": round(custo * retorno_emp, 2),
                "perda_esperada_empirica": round(custo * (1 - retorno_emp), 2),
            }
        )
    df_ev = pd.DataFrame(linhas)
    df_ev.to_csv(results_dir / "valor_esperado_por_modalidade.csv", index=False, encoding="utf-8")
    saida["valor_esperado"] = df_ev.to_dict(orient="records")

    # Popularidade
    modelo = pop.estimar_modelo(base)
    pop.salvar_modelo(modelo)
    pop.comparar_com_historico().to_csv(
        results_dir / "popularidade_por_faixa.csv", index=False, encoding="utf-8"
    )
    saida["popularidade"] = {
        "r2": modelo["r2"],
        "n_concursos": modelo["n_concursos"],
        "validacao": modelo["validacao_fora_da_amostra"],
        "resumo_indice": pop.resumo_distribuicao(modelo, n=20_000),
    }

    # Rodas
    tabela_rodas((9, 10, 11, 12, 13, 14, 15)).to_csv(
        results_dir / "rodas_garantia_4se6.csv", index=False, encoding="utf-8"
    )

    # Aleatoriedade
    rel = aleat.bateria_completa(base, n_sim_calibracao=60)
    (results_dir / "testes_aleatoriedade.json").write_text(
        json.dumps(rel, ensure_ascii=False, indent=2, default=float), encoding="utf-8"
    )
    saida["testes_rejeitados_5pct"] = rel["testes_rejeitados_5pct"]
    saida["veredito"] = rel["veredito"]

    # Auditoria das eras de preço + Mega da Virada
    estimar_epocas_de_preco_por_dados(base).to_csv(
        results_dir / "auditoria_epocas_preco.csv", index=False, encoding="utf-8"
    )
    prem.historico_mega_da_virada(base).to_csv(
        results_dir / "mega_da_virada_historico.csv", index=False, encoding="utf-8"
    )
    return saida


def executar_pipeline(
    orcamento: float = 200.0,
    participantes: int = 4,
    seed: int = 42,
    n_sim_uniformidade: int = 10_000,
    n_sim_carteiras: int = 100_000,
    atualizar_online: bool = False,
) -> dict:
    raiz = localizar_raiz_projeto()
    results_dir = raiz / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    if atualizar_online:
        ok, msg, _ = atualizar_historico_caixa(raiz)
        print(f"[Coleta CAIXA] {msg}")
        if not ok:
            inicializar_dados_offline(raiz)
    else:
        inicializar_dados_offline(raiz)

    dados = carregar_dados_projeto(raiz)
    modo = dados["modo"]
    pesquisa = dados["pesquisa_previa"]

    if modo == "completa_concurso_a_concurso":
        contagens, n_conc = extrair_contagens_de_historico(dados["df_historico"])
    else:
        df_p = dados["df_frequencias_pesquisa"]
        contagens = dict(zip(df_p["dezena"].astype(int), df_p["aparicoes"].astype(int)))
        n_conc = int(pesquisa["total_concursos"])

    # 1. Estatística histórica rigorosa + Monte Carlo de uniformidade
    df_freq = calcular_tabela_frequencias(contagens, n_conc)
    teste_q = teste_qui_quadrado_sem_reposicao(contagens, n_conc)
    mc_unif = simulacao_monte_carlo_uniformidade(
        contagens, n_conc, n_simulacoes=n_sim_uniformidade, seed=seed
    )

    # 2. Tabela oficial de modalidades (6 a 20 dezenas)
    df_mod = tabela_modalidades(orcamento=orcamento, preco_simples=PRECO_APOSTA_SIMPLES_PADRAO)
    df_mod.to_csv(results_dir / "comparacao_modalidades.csv", index=False, encoding="utf-8")

    # 3. Recomendação automática (Cenários A-F) + 6 estratégias em igualdade de condições
    recomendacao = comparar_cenarios_e_recomendar(
        orcamento=orcamento,
        participantes=participantes,
        df_freq_completa=df_freq,
        preco_simples=PRECO_APOSTA_SIMPLES_PADRAO,
        seed=seed,
    )
    df_est, _ = comparar_todas_estrategias(
        orcamento=orcamento,
        df_freq_completa=df_freq,
        preco_simples=PRECO_APOSTA_SIMPLES_PADRAO,
        seed=seed,
    )
    df_est.to_csv(results_dir / "comparacao_estrategias.csv", index=False, encoding="utf-8")

    # 4. Simulação Monte Carlo das carteiras (>= 100.000 sorteios)
    carteiras_sim = {
        f"Cen. {cod} — {recomendacao['tabela'].loc[recomendacao['tabela']['Código']==cod, 'Estratégia'].iloc[0]}": cart
        for cod, cart in recomendacao["carteiras"].items()
    }
    df_sim, _ = simular_varias_carteiras(carteiras_sim, n_sorteios=n_sim_carteiras, seed=seed)
    df_sim.to_csv(results_dir / "simulacao_monte_carlo_carteiras.csv", index=False, encoding="utf-8")

    # 5. Exportação da carteira recomendada (CSV) + recibos CAIXA + rateio participantes
    cod_rec = recomendacao["explicacao"]["codigo_recomendado"]
    carteira_rec = recomendacao["carteiras"][cod_rec]
    exportar_apostas_csv(
        carteira_rec,
        results_dir / "apostas_geradas.csv",
        estrategia=f"Cenário {cod_rec} — Otimização combinatória",
        seed=seed,
        preco_simples=PRECO_APOSTA_SIMPLES_PADRAO,
    )

    plano_recibos = planejar_recibos_bolao_caixa(
        carteira_rec,
        n_cotas=participantes,
        preco_simples=PRECO_APOSTA_SIMPLES_PADRAO,
        tarifa_servico_pct=0.0,
    )
    plano_recibos["recibos"].to_csv(results_dir / "recibos_bolao_caixa.csv", index=False, encoding="utf-8")

    lista_part = [
        {"nome": f"Participante {i}", "contribuicao": orcamento / participantes, "cotas": 1}
        for i in range(1, participantes + 1)
    ]
    df_part = montar_tabela_participantes(
        lista_part,
        custo_total_bolao=plano_recibos["total_facial"],
        premio_simulado_sena=1_000_000_000.0,
    )
    df_part.to_csv(results_dir / "participacao_bolao.csv", index=False, encoding="utf-8")

    # 6. Relatório estatístico em PDF
    gerar_relatorio_estatistico_pdf(
        caminho_pdf=results_dir / "relatorio_estatistico.pdf",
        df_freq=df_freq,
        teste_global=teste_q,
        mc_uniformidade=mc_unif,
        recomendacao=recomendacao,
        df_estrategias=df_est,
        df_sim_carteiras=df_sim,
        plano_recibos=plano_recibos,
        metadata=dados["metadata"],
    )

    # 7. Camada analítica profunda (valor esperado, popularidade/rateio, rodas,
    #    testes de aleatoriedade, auditoria de preços)
    analiticos = gerar_entregaveis_analiticos(results_dir, seed=seed)

    return {
        "df_freq": df_freq,
        "teste_q": teste_q,
        "mc_unif": mc_unif,
        "recomendacao": recomendacao,
        "df_est": df_est,
        "df_sim": df_sim,
        "plano_recibos": plano_recibos,
        "df_part": df_part,
        "analiticos": analiticos,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Executa pipeline completa Mega-Sena Analytics.")
    parser.add_argument("--orcamento", type=float, default=200.0)
    parser.add_argument("--participantes", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--atualizar-caixa", action="store_true")
    args = parser.parse_args()

    res = executar_pipeline(
        orcamento=args.orcamento,
        participantes=args.participantes,
        seed=args.seed,
        atualizar_online=args.atualizar_caixa,
    )
    print("Pipeline concluída com sucesso! Entregáveis salvos em results/.")
