"""Roda o projeto inteiro: gera dados, aplica regras, mede e desenha.

Uso: python main.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gerar_dados import gerar_transacoes
from regras import aplicar_regras, avaliar


def desenhar_grafico(df, metricas, caminho="outputs/resultado.png"):
    fig, (eixo1, eixo2) = plt.subplots(1, 2, figsize=(11, 4.2))

    # Esquerda: precisão e recall lado a lado.
    nomes = ["Precisão", "Recall", "F1"]
    valores = [metricas["precisao"], metricas["recall"], metricas["f1"]]
    barras = eixo1.bar(nomes, [v * 100 for v in valores], color=["#0066C0", "#34A853", "#123A5C"])
    eixo1.set_ylim(0, 100)
    eixo1.set_ylabel("%")
    eixo1.set_title("Resultado das regras")
    for barra, valor in zip(barras, valores):
        eixo1.text(barra.get_x() + barra.get_width() / 2, valor * 100 + 2,
                   f"{valor:.1%}", ha="center", fontsize=10)

    # Direita: distribuição dos pontos, separando fraude de compra normal.
    eixo2.hist(df.loc[df["fraude"] == 0, "pontos"], bins=range(0, 121, 10),
               alpha=0.7, label="Compra normal", color="#0066C0")
    eixo2.hist(df.loc[df["fraude"] == 1, "pontos"], bins=range(0, 121, 10),
               alpha=0.7, label="Fraude plantada", color="#C0392B")
    eixo2.axvline(50, color="black", linestyle="--", linewidth=1)
    eixo2.set_yscale("log")
    eixo2.text(52, 700, "limite do alerta (50)", fontsize=9)
    eixo2.set_xlabel("Pontos da transação")
    eixo2.set_ylabel("Transações (escala log)")
    eixo2.set_title("Pontos: normal x fraude")
    eixo2.legend(loc="upper right")

    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def main():
    transacoes = gerar_transacoes()
    resultado = aplicar_regras(transacoes)
    metricas = avaliar(resultado)

    transacoes.to_csv("dados/transacoes.csv", index=False)
    resultado.to_csv("dados/transacoes_com_alerta.csv", index=False)
    desenhar_grafico(resultado, metricas)

    print(f"Transações: {len(resultado)}")
    print(f"Fraudes plantadas: {int(resultado['fraude'].sum())} "
          f"({resultado['fraude'].mean():.1%} da base)")
    print(f"Alertas gerados: {int(resultado['alerta'].sum())}")
    print()
    print(f"Fraudes pegas (VP):        {metricas['verdadeiro_positivo']}")
    print(f"Alertas à toa (FP):        {metricas['falso_positivo']}")
    print(f"Fraudes que passaram (FN): {metricas['falso_negativo']}")
    print()
    print(f"Precisão: {metricas['precisao']:.1%}  "
          "(dos alertas, quantos eram fraude)")
    print(f"Recall:   {metricas['recall']:.1%}  "
          "(das fraudes, quantas foram pegas)")
    print(f"F1:       {metricas['f1']:.1%}")
    print(f"Falsos positivos sobre compras normais: "
          f"{metricas['taxa_falso_positivo']:.2%}")
    print()
    print("Gráfico salvo em outputs/resultado.png")
    print("Alertas para olhar na mão: dados/transacoes_com_alerta.csv")


if __name__ == "__main__":
    main()
