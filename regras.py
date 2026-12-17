"""Regras de detecção de fraude, com pontuação.

Cada regra soma pontos quando encontra um sinal estranho. No fim,
transação com 50 pontos ou mais vira alerta para análise.

Regra sozinha não bloqueia nada aqui. Sinal isolado acontece com
cliente legítimo o tempo todo: quem viaja compra em outra cidade,
quem acorda cedo compra de madrugada. O que chama atenção é o
conjunto.
"""

import pandas as pd

LIMITE_ALERTA = 50

PONTOS = {
    "valor_atipico": 35,      # valor acima de 3x o ticket médio do cliente
    "rajada": 30,             # 3ª compra ou mais em 10 minutos
    "cidade_diferente": 20,   # fora da cidade base do cliente
    "madrugada": 15,          # entre 0h e 5h
    "teste_antes": 40,        # compra de até R$ 5 nos 30 min antes de uma compra alta
}


def _compras_recentes(grupo, minutos):
    """Conta quantas compras do mesmo cliente vieram logo antes.

    Para cada transação, olha a janela anterior (ex.: últimos 10
    minutos) e conta quantas compras já tinham acontecido nela.
    """
    tempos = grupo["data_hora"].values
    contagens = []
    for i, tempo in enumerate(tempos):
        janela_inicio = tempo - pd.Timedelta(minutes=minutos).to_timedelta64()
        anteriores = tempos[:i]
        contagens.append(int(((anteriores >= janela_inicio) & (anteriores < tempo)).sum()))
    return contagens


def _teve_teste_antes(grupo):
    """True se houve compra de até R$ 5 nos 30 minutos anteriores.

    Fraudador costuma testar o cartão com valor baixo antes de
    tentar a compra grande. Sozinho, teste não quer dizer nada.
    Junto de compra alta logo depois, pesa bastante.
    """
    tempos = grupo["data_hora"].values
    valores = grupo["valor"].values
    resultado = []
    for i, tempo in enumerate(tempos):
        janela_inicio = tempo - pd.Timedelta(minutes=30).to_timedelta64()
        anteriores = (tempos[:i] >= janela_inicio) & (tempos[:i] < tempo)
        resultado.append(bool((valores[:i][anteriores] <= 5).any()))
    return resultado


def aplicar_regras(df):
    """Recebe as transações e devolve cópia com pontos, motivos e alerta."""
    df = df.sort_values(["cliente_id", "data_hora"]).copy()

    df["compras_10min_antes"] = 0
    df["teve_teste_antes"] = False
    for _, grupo in df.groupby("cliente_id"):
        df.loc[grupo.index, "compras_10min_antes"] = _compras_recentes(grupo, 10)
        df.loc[grupo.index, "teve_teste_antes"] = _teve_teste_antes(grupo)

    sinais = pd.DataFrame(index=df.index)
    sinais["valor_atipico"] = df["valor"] > 3 * df["ticket_medio_cliente"]
    # 2 compras nos 10 min anteriores = esta é a 3ª da sequência.
    sinais["rajada"] = df["compras_10min_antes"] >= 2
    sinais["cidade_diferente"] = df["cidade"] != df["cidade_base"]
    sinais["madrugada"] = df["data_hora"].dt.hour < 5
    sinais["teste_antes"] = df["teve_teste_antes"] & (df["valor"] >= 500)

    df["pontos"] = sum(sinais[regra] * pontos for regra, pontos in PONTOS.items())
    df["motivos"] = sinais.apply(
        lambda linha: ", ".join(regra for regra in PONTOS if linha[regra]), axis=1
    )
    df["alerta"] = (df["pontos"] >= LIMITE_ALERTA).astype(int)
    return df.sort_values("data_hora").reset_index(drop=True)


def avaliar(df):
    """Compara alerta com a fraude plantada e devolve as métricas.

    precisão: dos alertas gerados, quantos eram fraude de verdade.
              Precisão baixa = equipe analisando alerta à toa.
    recall:   das fraudes que existiam, quantas o alerta pegou.
              Recall baixo = fraude passando.
    """
    vp = int(((df["alerta"] == 1) & (df["fraude"] == 1)).sum())  # pegou fraude
    fp = int(((df["alerta"] == 1) & (df["fraude"] == 0)).sum())  # alertou à toa
    fn = int(((df["alerta"] == 0) & (df["fraude"] == 1)).sum())  # fraude passou
    vn = int(((df["alerta"] == 0) & (df["fraude"] == 0)).sum())  # normal, sem alerta

    precisao = vp / (vp + fp) if vp + fp else 0.0
    recall = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
    taxa_falso_positivo = fp / (fp + vn) if fp + vn else 0.0

    return {
        "verdadeiro_positivo": vp,
        "falso_positivo": fp,
        "falso_negativo": fn,
        "verdadeiro_negativo": vn,
        "precisao": precisao,
        "recall": recall,
        "f1": f1,
        "taxa_falso_positivo": taxa_falso_positivo,
    }
