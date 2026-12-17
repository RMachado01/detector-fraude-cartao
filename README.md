# Detector de fraude em cartão com regras

Trabalho com dados numa central de segurança do setor bancário e quis montar um projeto de prevenção a fraudes que eu conseguisse explicar inteiro, sem caixa-preta. Então fiz o caminho mais simples: regras com pontuação, do tipo que uma equipe de risco consegue ler, discutir e ajustar.

Os dados são todos sintéticos, gerados pelo próprio código. Nenhum dado real de cliente ou de empresa entra aqui.

![Resultado das regras](outputs/resultado.png)

## O que o projeto faz

O código gera um mês de transações de 200 clientes. Cada cliente tem uma cidade base e um ticket médio, que é quanto ele costuma gastar por compra. No meio das compras normais, planto episódios de fraude seguindo padrões conhecidos: teste de valor baixo antes de compra alta, sequência rápida de compras e compra alta de madrugada em outra cidade.

Depois cada transação passa pelas regras e ganha pontos. Com 50 pontos ou mais, ela vira alerta.

## As regras

| Regra | Quando pontua | Pontos |
|---|---|---|
| `teste_antes` | compra de até R$ 5 nos 30 minutos antes de uma compra de R$ 500 ou mais | 40 |
| `valor_atipico` | valor acima de 3x o ticket médio do cliente | 35 |
| `rajada` | terceira compra ou mais em 10 minutos | 30 |
| `cidade_diferente` | compra fora da cidade base do cliente | 20 |
| `madrugada` | compra entre 0h e 5h | 15 |

Sinal isolado não gera alerta. Quem viaja compra em outra cidade, e isso soma só 20 pontos. O alerta sai quando os sinais aparecem juntos, que é como a fraude costuma aparecer.

Cada alerta guarda os motivos em texto, numa coluna chamada `motivos`. Quem for analisar sabe na hora por que aquela transação caiu na fila.

## Resultado

Rodando com a semente padrão (`seed=42`), a base tem 11.307 transações e 229 fraudes plantadas, uns 2% do total. As regras geraram 147 alertas.

- Precisão de 88,4%: dos 147 alertas, 130 eram fraude. Sobraram 17 alertas à toa.
- Recall de 56,8%: das 229 fraudes, 130 foram pegas e 99 passaram.
- Falsos positivos em 0,15% das compras normais.

O recall é a parte fraca e eu sei o porquê. A primeira compra de um episódio de rajada ainda não tem sequência para a regra enxergar, e a compra de teste, sozinha, parece uma compra comum de R$ 2. Baixar o limite do alerta pega mais fraude, mas o número de alertas à toa sobe rápido. Testei limite 30: o recall foi para 65,1% e os falsos positivos pularam de 17 para 280. Para uma equipe que analisa alerta na mão, esse custo importa.

## Como rodar

```bash
pip install -r requirements.txt
python main.py
pytest
```

O `main.py` gera os dados, aplica as regras, imprime as métricas e salva o gráfico em `outputs/resultado.png`. Os CSVs ficam em `dados/`, incluindo a base com pontos, motivos e alerta de cada transação.

## Arquivos

- `gerar_dados.py` monta a base sintética com as fraudes plantadas.
- `regras.py` tem a pontuação, os motivos e o cálculo das métricas.
- `main.py` roda tudo e desenha o gráfico.
- `tests/test_regras.py` testa cada regra com casos montados na mão.

## Como eu explico esse projeto

Roteiro de um minuto:

"Eu montei um detector de fraude em cartão usando regras com pontuação. Primeiro eu gero os dados, porque dado real de fraude eu não posso usar. São 200 clientes, um mês de compras, e eu planto fraudes com padrões que a gente conhece da área: teste de valor baixo antes da compra alta, rajada de compras em poucos minutos, compra de madrugada em outra cidade. Depois cada transação ganha pontos por sinal estranho, e com 50 pontos vira alerta, já com o motivo escrito. No resultado, 88% dos alertas eram fraude de verdade, e eu peguei 57% das fraudes plantadas. O que passou foi principalmente o começo dos episódios, quando ainda não tem sinal suficiente. Eu escolhi regra em vez de modelo porque na área de risco alguém precisa explicar por que uma compra foi barrada, e com regra essa explicação vem junto com o alerta."

Perguntas que podem vir:

**Por que não usou machine learning?**
Porque eu queria um projeto que eu explico inteiro e que mostra o raciocínio de risco. Regra tem outra vantagem prática: o motivo do alerta vem escrito, e ajustar um limite é mudar um número. Um modelo seria o próximo passo, comparando com essa base de regras para saber se ele ganha de verdade.

**Precisão e recall, qual importa mais?**
Depende do custo de cada erro. Recall baixo deixa fraude passar e vira prejuízo. Precisão baixa enche a fila de alerta à toa e a equipe para de confiar no sistema. Nesse projeto eu preferi precisão alta porque o alerta aqui pede análise humana, e análise humana é o recurso escasso.

**Como você escolheu os pontos de cada regra?**
Pelo quanto cada sinal, sozinho, indica fraude. Teste antes de compra alta é o sinal mais forte, então vale 40. Cidade diferente e madrugada acontecem com cliente legítimo, então valem menos e só pesam junto de outro sinal. Os valores são um ponto de partida para discutir, e o código deixa isso fácil de mudar.

**Os dados são reais?**
Não, são sintéticos, gerados por código com semente fixa para o resultado ser reproduzível. O formato imita uma base de transações, com cidade base e ticket médio por cliente. Com dado real, os limites teriam que ser calibrados no histórico de cada carteira.

**O que você faria a seguir?**
Olharia as fraudes que passaram para achar padrão novo antes de mexer nos limites. Depois testaria uma regra de velocidade por valor acumulado na última hora. Só então compararia com um modelo simples, tipo regressão logística, usando as regras como referência.
