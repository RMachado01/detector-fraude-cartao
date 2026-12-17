"""Testes das regras. Cada teste monta um caso pequeno na mão."""

import pandas as pd

from gerar_dados import gerar_transacoes
from regras import aplicar_regras, avaliar


def transacao(cliente=1, quando="2026-11-10 14:00", valor=100.0,
              cidade="São Paulo", cidade_base="São Paulo", ticket=100.0, fraude=0):
    return {
        "cliente_id": cliente,
        "data_hora": pd.Timestamp(quando),
        "valor": valor,
        "cidade": cidade,
        "cidade_base": cidade_base,
        "ticket_medio_cliente": ticket,
        "categoria": "loja",
        "fraude": fraude,
    }


def test_compra_normal_nao_alerta():
    df = pd.DataFrame([transacao()])
    resultado = aplicar_regras(df)
    assert resultado.loc[0, "pontos"] == 0
    assert resultado.loc[0, "alerta"] == 0


def test_valor_atipico_soma_pontos():
    # R$ 400 para quem costuma gastar R$ 100: acima de 3x o ticket.
    df = pd.DataFrame([transacao(valor=400.0)])
    resultado = aplicar_regras(df)
    assert "valor_atipico" in resultado.loc[0, "motivos"]
    assert resultado.loc[0, "pontos"] == 35


def test_cidade_e_madrugada_sozinhas_nao_alertam():
    # Viajar e comprar de madrugada acontece. 20 + 15 = 35, sem alerta.
    df = pd.DataFrame([transacao(quando="2026-11-10 03:00", cidade="Campinas")])
    resultado = aplicar_regras(df)
    assert resultado.loc[0, "pontos"] == 35
    assert resultado.loc[0, "alerta"] == 0


def test_rajada_pontua_a_partir_da_terceira():
    df = pd.DataFrame([
        transacao(quando="2026-11-10 14:00"),
        transacao(quando="2026-11-10 14:03"),
        transacao(quando="2026-11-10 14:06"),
    ])
    resultado = aplicar_regras(df)
    assert "rajada" not in resultado.loc[0, "motivos"]
    assert "rajada" not in resultado.loc[1, "motivos"]
    assert "rajada" in resultado.loc[2, "motivos"]


def test_teste_antes_de_compra_alta_alerta():
    df = pd.DataFrame([
        transacao(quando="2026-11-10 14:00", valor=2.0),
        transacao(quando="2026-11-10 14:10", valor=800.0, cidade="Campinas"),
    ])
    resultado = aplicar_regras(df)
    compra_alta = resultado.iloc[1]
    assert "teste_antes" in compra_alta["motivos"]
    assert compra_alta["alerta"] == 1


def test_teste_antes_de_compra_baixa_nao_pontua():
    # Teste seguido de compra comum não é o padrão que a regra procura.
    df = pd.DataFrame([
        transacao(quando="2026-11-10 14:00", valor=2.0),
        transacao(quando="2026-11-10 14:10", valor=80.0),
    ])
    resultado = aplicar_regras(df)
    assert "teste_antes" not in resultado.iloc[1]["motivos"]


def test_avaliar_conta_certo():
    df = pd.DataFrame({
        "alerta": [1, 1, 0, 0],
        "fraude": [1, 0, 1, 0],
    })
    metricas = avaliar(df)
    assert metricas["verdadeiro_positivo"] == 1
    assert metricas["falso_positivo"] == 1
    assert metricas["falso_negativo"] == 1
    assert metricas["precisao"] == 0.5
    assert metricas["recall"] == 0.5


def test_base_gerada_tem_fraude_e_eh_reproduzivel():
    primeira = gerar_transacoes(n_clientes=20)
    segunda = gerar_transacoes(n_clientes=20)
    assert primeira["fraude"].sum() > 0
    assert len(primeira) == len(segunda)
    assert primeira["valor"].sum() == segunda["valor"].sum()
