# Contexto e decisões metodológicas

## Objetivo

O projeto investiga se informações anteriores ou contemporâneas a 2024 ajudam a
prever o IDEB 2025 dos anos iniciais das redes municipais brasileiras. O IDEB
2025 é usado somente como variável-alvo.

## Fontes

- IDEB 2023 e 2025: arquivo municipal do INEP incluído em
  `data/raw/ideb_anos_iniciais_municipios_2025.xlsx`;
- Censo Escolar 2024: microdados da educação básica do INEP;
- PIB municipal: arquivo manual da tabela 5938 do SIDRA/IBGE, ano 2023;
- população residente: arquivo manual da tabela 9514 do SIDRA/IBGE, ano 2022.

## Preparação do IDEB

Foi mantida a rede municipal e a interseção entre os municípios com IDEB 2023 e
2025, resultando em 5.196 municípios. `VL_OBSERVADO_2023` é uma variável
histórica; `VL_OBSERVADO_2025` é o alvo.

## Preparação do Censo Escolar

O arquivo foi validado antes do uso: separador `;`, codificação `latin1`, 426
colunas, 215.545 linhas, ano 2024 e chaves sem duplicidades. Foram selecionadas
colunas de identificação, filtros, infraestrutura, tecnologia, matrículas,
docentes e turmas.

O recorte principal manteve escolas municipais (`TP_DEPENDENCIA=3`), em
funcionamento (`TP_SITUACAO_FUNCIONAMENTO=1`) e com oferta dos anos iniciais
(`IN_FUND_AI=1`). O resultado contém 70.306 escolas e cobre todos os 5.196
municípios do IDEB.

## Valores nulos e zeros

Os nulos de `IN_BANDA_LARGA` ocorreram exclusivamente quando `IN_INTERNET=0`.
Eles foram convertidos para zero por uma regra estrutural de não aplicabilidade,
sem alterar as demais colunas.

Os zeros simultâneos em `QT_DOC_FUND_AI` e `QT_TUR_FUND_AI` foram mantidos. Eles
ocorreram em 12.013 escolas, com forte concentração em escolas rurais. Conforme
a regra de declaração considerada para escolas multisseriadas, esses zeros são
valores válidos usados para evitar duplicação de docentes e turmas entre etapas;
não representam automaticamente ausência de profissionais ou de classes.
Portanto, não foram imputados nem convertidos para nulos. Essas duas variáveis
ficaram fora da primeira agregação municipal para evitar interpretar os zeros
sem aplicar explicitamente a regra de declaração no cálculo municipal.

## Agregação municipal

Os indicadores `IN_*`, originalmente binários, foram resumidos como proporções
de escolas com o recurso. `TP_LOCALIZACAO` virou proporção de escolas rurais.
`CO_ENTIDADE` foi contado como número de escolas. `QT_MAT_FUND_AI` foi resumida
por total, média e mediana.

## IBGE

O PIB per capita foi calculado como PIB de 2023 dividido pela população do
Censo 2022. É uma aproximação, pois os anos de referência são diferentes.

## Modelagem

Na primeira rodada, os municípios foram separados em 70% treino, 15% validação
e 15% teste, com `random_state=42`. Na etapa posterior, os mesmos 780 municípios
do teste foram preservados, enquanto os outros 4.416 municípios foram usados
em validação cruzada com cinco partes e embaralhamento (`random_state=42`). A
seleção de cada configuração foi feita com treino, validação ou validação
cruzada, sem usar as métricas do teste como critério de escolha. O mesmo teste
foi reutilizado para avaliar as configurações selecionadas em rodadas distintas.

Foram comparados baseline da média, Ridge, Random Forest e
HistGradientBoosting. A melhor primeira configuração foi Ridge com IDEB 2023 e
variáveis do Censo Escolar. O resultado no teste foi MAE 0,360, RMSE 0,488 e
R² 0,688.

As variáveis adicionais de docentes e turmas foram agregadas em um experimento
separado. Elas não foram escolhidas pela validação cruzada porque não reduziram
consistentemente o erro. Os indicadores educacionais adicionais do INEP ficaram
fora porque sua inclusão exigiria confirmar granularidade, chave municipal e
regras de agregação compatíveis.

## Critérios de escolha das variáveis

As variáveis foram selecionadas considerando quatro critérios:

1. disponibilidade até 2024;
2. possibilidade de conversão para uma linha por município;
3. relação plausível com oferta educacional, condições escolares ou contexto
   socioeconômico;
4. capacidade de explicar claramente o significado e o tratamento da variável.

O IDEB 2023 foi escolhido como histórico do próprio município. As variáveis do
Censo foram escolhidas para representar tamanho da rede, matrículas,
localização, infraestrutura física e conectividade. As variáveis do IBGE foram
incluídas para representar contexto econômico e demográfico.

Não foram usadas como preditoras as colunas de identificação, nomes dos
municípios ou o código `CO_MUNICIPIO`. O IDEB 2025 aparece exclusivamente como
alvo.

## Regras de agregação

O Censo Escolar possui uma linha por escola, mas o IDEB usado no projeto possui
uma linha por município. Por isso, as variáveis foram agregadas conforme sua
natureza:

- indicadores `IN_*` binários: média, interpretada como proporção de escolas
  com o recurso;
- localização: proporção de escolas rurais ou em localização diferenciada;
- `CO_ENTIDADE`: contagem de escolas únicas;
- `QT_MAT_FUND_AI`: soma, média e mediana das matrículas;
- docentes e turmas: mantidos fora da primeira agregação municipal enquanto a
  regra de declaração multisseriada não for aplicada de maneira específica.

Não foi aplicada uma média genérica a todas as colunas.

## Controle temporal e leakage

As entradas do modelo possuem as seguintes referências:

- IDEB histórico: 2023;
- Censo Escolar: 2024;
- PIB: 2023;
- população: 2022.

O IDEB 2025 é usado somente como `y`. Também foram preservados conjuntos de
treino, validação e teste separados. Imputação e padronização, quando
necessárias, são aprendidas dentro do pipeline e somente com os dados de
treinamento.

## Resultados preliminares

A base final possui 5.196 municípios. A primeira comparação utilizou baseline
da média, Ridge, Random Forest e HistGradientBoosting. A configuração inicial
com melhor desempenho foi a Ridge usando o IDEB 2023 e as variáveis do Censo,
com MAE de aproximadamente 0,360, RMSE de 0,488 e R² de 0,688 no teste.

Esse resultado é preliminar e não deve ser interpretado como causalidade. Ele
indica apenas o desempenho preditivo observado no protocolo definido.

## Novos experimentos e decisão atual

Foram comparados quatro grupos: baseline, Censo ampliado com docentes e turmas,
Censo com variáveis do IBGE e a combinação do Censo ampliado com o IBGE. Também
foram comparados Ridge com `alpha` igual a 0,01, 0,1, 1, 10 e 100 e
HistGradientBoosting.

A configuração escolhida foi a Ridge com o grupo baseline e `alpha=10`. Na
validação cruzada, apresentou MAE médio de 0,354 ± 0,008, RMSE médio de 0,487 ±
0,016 e R² médio de 0,700 ± 0,023. Depois de selecionada, foi treinada em todo
o conjunto de desenvolvimento e avaliada no teste: MAE 0,360, RMSE 0,488 e
R² 0,688. Essa avaliação é referente a esta rodada; o conjunto de teste também
foi usado nas demais rodadas do projeto.

O resultado confirma o desempenho da primeira rodada. As variáveis adicionais
de docentes, turmas e IBGE não trouxeram ganho consistente, portanto o baseline
foi mantido por ser mais simples e mais fácil de interpretar.

## Limitações e decisões provisórias

O modelo é preditivo e não permite concluir que infraestrutura, PIB ou qualquer
outra variável cause mudanças no IDEB. A tendência de superestimar municípios
com IDEB baixo e subestimar municípios com IDEB alto caracteriza regressão à
média. Ela pode estar relacionada à concentração dos dados em faixas semelhantes,
à regularização da Ridge e à ausência de variáveis que expliquem melhor os
casos extremos.

A configuração atual ainda é uma escolha de projeto, não um modelo definitivo.
Após a busca ampliada, permanecem como próximos passos comparar a estabilidade
das configurações próximas, revisar os maiores erros e consolidar a escolha do
modelo com base em desempenho, simplicidade e limitações do protocolo.

## Verificações metodológicas antes dos experimentos de transformação

Antes de iniciar os testes de transformação, foram conferidos os pontos que
podem invalidar a comparação dos modelos:

- a base final tem 5.196 municípios, 35 colunas, nenhuma duplicidade municipal
  e nenhum valor nulo;
- o Censo filtrado tem 70.306 escolas, 33 colunas, entidades únicas e ano
  exclusivo de 2024;
- todos os 5.196 municípios do IDEB foram cobertos pelo Censo filtrado e pelos
  dois arquivos manuais do IBGE, sem duplicidade ou perda no relacionamento;
- as proporções agregadas estão entre 0 e 1 e as contagens não apresentam
  valores negativos;
- `VL_OBSERVADO_2025`, `CO_MUNICIPIO`, nomes e UF não entram como preditores;
- as variáveis usadas como entrada referem-se a 2022, 2023 ou 2024; o IDEB 2025
  aparece somente como alvo;
- o conjunto de teste contém os mesmos 780 municípios da separação anterior e
  não foi usado para selecionar a configuração na validação cruzada;
- imputação e padronização ficam dentro do pipeline, sendo ajustadas somente
  nas amostras de treinamento.

Há uma ressalva metodológica: rodadas anteriores, incluindo os treinos
ampliados, também calcularam métricas no mesmo conjunto de teste. Essas métricas
não foram usadas para escolher as configurações, mas o teste foi consultado em
mais de uma rodada. Portanto, os resultados de teste não são avaliações
independentes e devem ser apresentados como comparações descritivas; a seleção
deve continuar baseada na validação cruzada.

Naquele ponto, a revisão confirmou que o pipeline podia avançar para os
experimentos de transformação: o pré-processamento era ajustado dentro dos
pipelines e o teste permanecia fora do ajuste e da seleção. O teste já era
consultado para avaliação de rodadas anteriores. Permanecem como limitações a
natureza retrospectiva do alvo, a ausência de variáveis que expliquem os casos
extremos e a interpretação aproximada do PIB per capita.

## Avaliação de transformações

Foram comparadas quatro configurações usando Ridge e cinco valores de `alpha`:

- baseline sem transformação;
- baseline com `log1p` em número de escolas e medidas de matrículas;
- baseline + IBGE sem transformação;
- baseline + IBGE com `log1p` em escolas, matrículas, PIB, população e PIB per
  capita aproximado.

As variáveis escolhidas para `log1p` apresentaram assimetria elevada, sobretudo
PIB municipal (48,25), população (37,40), total de matrículas (23,62) e número
de escolas (11,40). As proporções e o IDEB não foram transformados.

Pelo menor RMSE médio na validação cruzada, a configuração selecionada foi
`ibge_log1p` com Ridge e `alpha=10`. Ela obteve MAE médio de 0,353 ± 0,007,
RMSE médio de 0,486 ± 0,015 e R² médio de 0,700 ± 0,023. Na avaliação desta
configuração no mesmo teste de 780 municípios, obteve MAE 0,359, RMSE 0,488 e
R² 0,688. Esse conjunto também foi usado em outras rodadas.

O ganho em relação ao baseline sem transformação foi pequeno: o RMSE médio
passou de 0,487 para 0,486. A diferença entre `ibge_log1p` e o baseline com
`log1p` também foi mínima, e não apareceu em todas as partes da validação.
Assim, o resultado indica que a transformação reduz a influência da assimetria,
mas ainda não prova que o IBGE ofereça um ganho robusto. A escolha deve ser
reavaliada junto com simplicidade e interpretação antes de declarar um modelo
definitivo.

## Busca ampliada de hiperparâmetros

Na busca ampliada, foram avaliadas 54 configurações com validação
cruzada de cinco partes nos mesmos 4.416 municípios de desenvolvimento. Foram
comparados Ridge, Random Forest e HistGradientBoosting nas representações
`baseline_log1p` e `ibge_log1p`. O teste de 780 municípios não participou da
busca nem da seleção, mas já havia sido usado para avaliação em rodadas
anteriores.

A melhor configuração na validação foi HistGradientBoosting no grupo
`baseline_log1p`, com 100 iterações, taxa de aprendizado 0,03, até 15 folhas e
regularização L2 igual a 1. Obteve RMSE médio 0,482 ± 0,010, MAE médio
0,353 ± 0,008 e R² médio 0,706 ± 0,018. No teste, obteve MAE 0,356, RMSE
0,485 e R² 0,692. Essa rodada supera levemente os resultados anteriores em
RMSE. A configuração permanece candidata até a revisão de estabilidade e das
limitações da busca.
