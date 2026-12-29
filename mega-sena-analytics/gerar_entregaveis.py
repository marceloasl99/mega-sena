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

    return {
        "df_freq": df_freq,
        "teste_q": teste_q,
        "mc_unif": mc_unif,
        "recomendacao": recomendacao,
        "df_est": df_est,
        "df_sim": df_sim,
        "plano_recibos": plano_recibos,
        "df_part": df_part,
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
