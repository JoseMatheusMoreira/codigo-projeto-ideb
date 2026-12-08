# Fala breve — novos experimentos

## Texto para apresentação

Depois de concluir o primeiro treinamento, nós realizamos uma nova etapa de
validação para verificar se o resultado era estável e se novas variáveis
melhorariam o modelo.

Primeiro, mantivemos separado o conjunto de teste, com 780 municípios, e usamos
os outros 4.416 municípios para uma validação cruzada em cinco partes. Assim,
evitamos escolher o modelo olhando repetidamente para o teste.

Comparamos quatro grupos de variáveis: o modelo baseline, o Censo Escolar com
as variáveis adicionais de docentes e turmas, o grupo com dados do IBGE e a
combinação de todas essas informações. Também comparamos a regressão Ridge,
com diferentes valores de regularização, e o
HistGradientBoosting.

O melhor resultado médio foi obtido pela Ridge com o grupo baseline e
`alpha=10`. Na validação cruzada, ela apresentou MAE médio de aproximadamente
0,354, RMSE de 0,487 e R² de 0,700. Depois de escolher a configuração, nós a
treinamos novamente usando todo o conjunto de desenvolvimento e avaliamos o
teste apenas uma vez. Nesse teste, o MAE foi 0,360, o RMSE foi 0,488 e o R² foi
0,688.

As variáveis adicionais de docentes e turmas e os dados do IBGE não produziram
uma melhora consistente na validação cruzada. Por isso, decidimos manter o
modelo baseline, que é mais simples e apresentou desempenho semelhante ou
melhor.

Também analisamos os erros. O modelo tende a prever valores acima do real para
municípios com IDEB mais baixo e abaixo do real para municípios com IDEB mais
alto. Esse comportamento é chamado de regressão à média e pode estar associado
à homogeneidade da base, à regularização da Ridge e à ausência de algumas
variáveis que diferenciam melhor os casos extremos.

Portanto, a conclusão desta etapa é que o pipeline está estável, o resultado
anterior foi confirmado e a configuração mais adequada até o momento é a Ridge
com as variáveis do baseline. Ainda não afirmamos causalidade nem consideramos
o modelo definitivo; os próximos passos são testar transformações, ampliar a
busca de hiperparâmetros e investigar melhor os municípios com maiores erros.

## Cola rápida dos números

| Item | Resultado |
|---|---:|
| Municípios no desenvolvimento | 4.416 |
| Municípios no teste | 780 |
| Validação cruzada | 5 partes |
| Modelo escolhido | Ridge, `alpha=10` |
| Grupo escolhido | IDEB 2023 + Censo Escolar |
| MAE médio na validação cruzada | 0,354 ± 0,008 |
| RMSE médio na validação cruzada | 0,487 ± 0,016 |
| R² médio na validação cruzada | 0,700 ± 0,023 |
| MAE no teste final | 0,360 |
| RMSE no teste final | 0,488 |
| R² no teste final | 0,688 |
