"""Gera transações de cartão sintéticas, com fraudes plantadas.

Nenhum dado real aqui. A ideia é imitar o formato de uma base de
transações para poder testar regras de detecção sem expor dado de
cliente nenhum.
"""

import numpy as np
import pandas as pd

CIDADES = [
    "São Bernardo do Campo",
    "São Paulo",
    "Santo André",
    "Diadema",
    "Mauá",
    "Guarulhos",
    "Osasco",
    "Campinas",
]

CATEGORIAS = ["mercado", "farmácia", "restaurante", "transporte", "loja", "assinatura"]


def _horario_normal(rng):
    """Compra comum acontece mais de dia. Madrugada é rara."""
    return int(rng.choice(range(24), p=_pesos_hora()))


def _pesos_hora():
    pesos = np.array(
        [1, 1, 1, 1, 1, 2, 4, 6, 8, 9, 10, 10, 10, 9, 9, 9, 8, 8, 7, 6, 5, 4, 3, 2],
        dtype=float,
    )
    return pesos / pesos.sum()


def gerar_transacoes(n_clientes=200, dias=30, seed=42):
    """Monta a base: compras normais + episódios de fraude plantados.

    Cada cliente tem uma cidade base e um ticket médio (quanto ele
    costuma gastar por compra). Isso vira coluna na base porque, num
    sistema de verdade, esse histórico existiria antes da transação.
    """
    rng = np.random.default_rng(seed)
    inicio = pd.Timestamp("2026-11-01")
    linhas = []

    clientes = []
    for cliente_id in range(1, n_clientes + 1):
        clientes.append(
            {
                "cliente_id": cliente_id,
                "cidade_base": rng.choice(CIDADES),
                "ticket_medio": float(rng.lognormal(mean=4.6, sigma=0.5)),  # ~R$ 100
            }
        )

    # Compras normais
    for cliente in clientes:
        n_compras = int(rng.integers(35, 75))
        for _ in range(n_compras):
            dia = int(rng.integers(0, dias))
            hora = _horario_normal(rng)
            minuto = int(rng.integers(0, 60))
            # Quase sempre na cidade base. Às vezes a pessoa viaja.
            if rng.random() < 0.95:
                cidade = cliente["cidade_base"]
            else:
                cidade = rng.choice(CIDADES)
            valor = float(rng.lognormal(mean=np.log(cliente["ticket_medio"]), sigma=0.55))
            linhas.append(
                {
                    "cliente_id": cliente["cliente_id"],
                    "data_hora": inicio + pd.Timedelta(days=dia, hours=hora, minutes=minuto),
                    "valor": round(max(valor, 3.0), 2),
                    "cidade": cidade,
                    "cidade_base": cliente["cidade_base"],
                    "ticket_medio_cliente": round(cliente["ticket_medio"], 2),
                    "categoria": rng.choice(CATEGORIAS),
                    "fraude": 0,
                }
            )

    # Fraudes plantadas. Cada episódio segue um padrão conhecido:
    # 1) teste de valor baixo e, logo depois, compra alta
    # 2) sequência rápida de compras (rajada)
    # 3) compra alta de madrugada, em outra cidade
    # Nem todo episódio tem todos os sinais. É de propósito: regra
    # nenhuma pega tudo, e o resultado precisa mostrar isso.
    n_episodios = 90
    for _ in range(n_episodios):
        cliente = clientes[int(rng.integers(0, n_clientes))]
        dia = int(rng.integers(0, dias))
        padrao = rng.choice(["teste_e_alta", "rajada", "madrugada"], p=[0.4, 0.35, 0.25])
        outra_cidade = rng.choice([c for c in CIDADES if c != cliente["cidade_base"]])

        def nova_fraude(quando, valor, cidade):
            linhas.append(
                {
                    "cliente_id": cliente["cliente_id"],
                    "data_hora": quando,
                    "valor": round(float(valor), 2),
                    "cidade": cidade,
                    "cidade_base": cliente["cidade_base"],
                    "ticket_medio_cliente": round(cliente["ticket_medio"], 2),
                    "categoria": rng.choice(["loja", "eletrônicos", "vale-presente"]),
                    "fraude": 1,
                }
            )

        if padrao == "teste_e_alta":
            base = inicio + pd.Timedelta(
                days=dia, hours=int(rng.integers(0, 22)), minutes=int(rng.integers(0, 50))
            )
            nova_fraude(base, rng.uniform(1, 5), outra_cidade)
            # A compra alta vem minutos depois do teste.
            nova_fraude(
                base + pd.Timedelta(minutes=int(rng.integers(2, 25))),
                cliente["ticket_medio"] * rng.uniform(4, 10),
                outra_cidade,
            )
        elif padrao == "rajada":
            base = inicio + pd.Timedelta(
                days=dia, hours=int(rng.integers(8, 22)), minutes=int(rng.integers(0, 50))
            )
            for i in range(int(rng.integers(3, 6))):
                nova_fraude(
                    base + pd.Timedelta(minutes=i * int(rng.integers(1, 4))),
                    cliente["ticket_medio"] * rng.uniform(1.5, 4),
                    outra_cidade if rng.random() < 0.7 else cliente["cidade_base"],
                )
        else:  # madrugada
            base = inicio + pd.Timedelta(
                days=dia, hours=int(rng.integers(0, 5)), minutes=int(rng.integers(0, 60))
            )
            nova_fraude(
                base,
                cliente["ticket_medio"] * rng.uniform(3, 8),
                outra_cidade,
            )

    df = pd.DataFrame(linhas).sort_values("data_hora").reset_index(drop=True)
    df.insert(0, "transacao_id", range(1, len(df) + 1))
    return df


if __name__ == "__main__":
    transacoes = gerar_transacoes()
    transacoes.to_csv("dados/transacoes.csv", index=False)
    print(f"{len(transacoes)} transações geradas")
    print(f"{transacoes['fraude'].sum()} fraudes plantadas "
          f"({transacoes['fraude'].mean():.1%} da base)")
