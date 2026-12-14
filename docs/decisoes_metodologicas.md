# Contexto e decisões metodológicas

## Objetivo e unidade de análise

A unidade de análise é o município. O estudo avalia em que medida o IDEB de 2023 e indicadores com anos de referência de 2022 a 2024 ajudam a estimar o IDEB de 2025 dos anos iniciais das redes municipais brasileiras. O recorte temporal considera o período retratado pela informação. A análise é retrospectiva e não pressupõe que todas as bases já estivessem publicadas em 2024.

As associações observadas não permitem atribuir efeitos causais à infraestrutura ou ao contexto econômico.

## Fontes de dados

- IDEB municipal de 2023 e 2025: planilha do INEP incluída em `data/raw/ideb_anos_iniciais_municipios_2025.xlsx`.
- Censo Escolar 2024: microdados do INEP em `data/raw/microdados_ed_basica_2024.csv.gz`.
- PIB municipal de 2023: tabela 5938 do SIDRA/IBGE, arquivo `data/raw/pib_municipios_2023.csv`.
- População de 2022: tabela 9514 do SIDRA/IBGE, arquivo `data/raw/censo_2022.csv`.

A base de modelagem reúne 5.196 municípios. `VL_OBSERVADO_2023` é a variável histórica e `VL_OBSERVADO_2025` é exclusivamente o alvo. Códigos, nomes e siglas identificam municípios, mas não são preditores.

## Preparação e agregação do Censo

O recorte principal contém 70.306 escolas municipais (`TP_DEPENDENCIA=3`), em funcionamento (`TP_SITUACAO_FUNCIONAMENTO=1`) e com oferta dos anos iniciais (`IN_FUND_AI=1`). As escolas são agregadas por município:

- indicadores binários `IN_*`: média das escolas, interpretada como proporção com o recurso;
- localização: proporções rural e diferenciada;
- matrículas dos anos iniciais: total, média e mediana;
- número de escolas: contagem de entidades únicas.

Os 10.177 valores ausentes de banda larga ocorreram quando a escola declarou não possuir internet. Foram tratados como zero por essa regra estrutural. As contagens `QT_DOC_FUND_AI` e `QT_TUR_FUND_AI` não têm valores ausentes no arquivo filtrado.

Os zeros simultâneos dessas duas contagens foram mantidos, sem imputação e sem exclusão. Eles aparecem em 12.013 escolas (17,1% do recorte), todas com matrículas positivas nos anos iniciais; 98,2% estão em área rural. A análise de sensibilidade mostrou que excluí-las removeria 29,7% das escolas rurais e 0,7% das urbanas, afetaria 2.252 municípios e deixaria dois sem escolas. Para cada município, foram comparadas as 22 proporções antes e depois da exclusão. Entre os 5.560 municípios que manteriam escolas nas duas situações, 35,6% teriam ao menos uma proporção alterada em mais de cinco pontos percentuais. Os dois municípios sem escolas após a exclusão já estavam fora da base de modelagem. Entre os 5.196 municípios modelados, a parcela afetada seria de 36,3%. O 95º percentil da mudança absoluta foi 30 pontos percentuais para `prop_rural` e cerca de 25–27 pontos para algumas proporções de infraestrutura. Por isso, todas as escolas elegíveis permanecem no denominador das proporções.

As variáveis adicionais de docentes e turmas — totais, médias, medianas e proporção de escolas com ambos os valores zerados — foram testadas em experimentos separados. Elas não melhoraram as métricas de forma consistente. Por isso, os modelos principais usam os indicadores calculados com todas as escolas elegíveis e deixam de fora as variáveis adicionais de docentes e turmas. A análise de sensibilidade é exploratória e não substitui a conferência do significado operacional das variáveis na documentação do Censo.

## Variáveis do IBGE

O PIB per capita aproximado é calculado dividindo o PIB de 2023 pela população de 2022. Como os anos de referência diferem, esse indicador é uma aproximação. As variáveis do IBGE foram comparadas com a base Censo + IDEB e não mostraram ganho uniforme.

## Protocolo de avaliação

A divisão aleatória (`random_state=42`) separou 3.637 municípios para treino, 779 para validação e 780 para teste. A validação cruzada reuniu treino e validação em um conjunto de desenvolvimento com 4.416 municípios. A busca ampliada compara 54 configurações de Ridge, Random Forest e HistGradientBoosting em validação cruzada de cinco partes. Vence o menor RMSE médio. Em caso de empate exato, prevalece o menor desvio-padrão do RMSE e, em seguida, o menor MAE médio. O R² complementa a avaliação. A imputação e a padronização, quando utilizadas, são ajustadas apenas nos dados de treino de cada divisão. A transformação `log1p` é aplicada dentro do pipeline e não estima parâmetros.

A análise exploratória inicial descreveu a amostra completa, inclusive a distribuição do alvo. O conjunto de teste foi consultado em várias rodadas do projeto. As métricas nele são, portanto, descritivas e não constituem avaliações independentes. A validação aninhada do Notebook 15 utiliza somente o desenvolvimento: cinco folds externos, cada qual com seleção em cinco folds internos. A parte externa estima o desempenho do processo de seleção; cada município recebe uma previsão externa (*out-of-fold*, OOF) sem participar do ajuste ou da seleção que a gerou. Essa avaliação não consulta o conjunto de teste.

## Modelo principal

Pelo menor RMSE médio na busca completa, o modelo principal é HistGradientBoosting com o grupo `baseline_log1p`: IDEB 2023 e variáveis agregadas do Censo; `log1p` em número de escolas e medidas de matrículas; sem as variáveis adicionais de docentes/turmas e sem as variáveis do IBGE. Os parâmetros selecionados são `max_iter=100`, `learning_rate=0.03`, `max_leaf_nodes=15` e `l2_regularization=1.0`.

Na validação cruzada da busca, essa configuração obteve MAE 0,3533 ± 0,0076, RMSE 0,4819 ± 0,0103 e R² 0,7057 ± 0,0185. Na validação aninhada, o procedimento de seleção variou entre folds: HistGradientBoosting foi escolhido em três, Ridge em dois; o grupo com IBGE foi escolhido em quatro folds. As previsões OOF conjuntas do procedimento tiveram MAE 0,3534, RMSE 0,4853 e R² 0,7028. Essa variação mostra que diferenças pequenas entre configurações e grupos não devem ser tratadas como evidência forte de superioridade.

A avaliação da configuração selecionada no conjunto de teste foi MAE 0,3565, RMSE 0,4846 e R² 0,6917. Como esse conjunto já foi consultado em outras rodadas, os números de teste são mantidos como registro descritivo. A seleção usou as métricas da validação cruzada.

## Erros e limitações

O erro é o IDEB observado menos o previsto. Valores positivos indicam subestimação e negativos indicam superestimação. O gráfico do erro contra o valor observado é descritivo, pois o próprio valor observado participa do cálculo do erro.

A análise OOF destacou os 5% maiores erros absolutos (corte de aproximadamente 0,954 ponto). Eles aparecem com mais frequência em municípios com redes menores e matrículas menores; a infraestrutura teve diferenças menos uniformes. Também há municípios em que o modelo subestima IDEB observado alto ou superestima IDEB baixo. Essas associações ajudam a localizar casos para revisão, mas não demonstram causas.

A amostra disponível e os dados agregados limitam a capacidade de representar diferenças dentro de cada município. O cálculo do PIB por habitante combina anos distintos. As proporções de infraestrutura descrevem a parcela das escolas com cada recurso, sem ponderação pelo número de alunos. O modelo não deve ser interpretado como estimativa causal nem como previsão validada para anos futuros.

## Reprodução

Os notebooks 01 a 08 utilizam as funções de `src/` para preparar os dados em `data/processed/`. O Notebook 09 calcula os diagnósticos da base municipal e os notebooks 10 a 15 contêm os experimentos de modelagem. A [ordem de execução](../README.md#notebooks-e-etapas-do-pipeline) indica a função de cada notebook.

O Notebook 15 recalcula as previsões externas a cada execução. A verificação pelo código municipal garante uma previsão por município de desenvolvimento. As tabelas e os gráficos podem ser consultados nos próprios notebooks. Os arquivos exportados, como as métricas por divisão e as previsões individuais, ficam em `results/` e são gerados localmente.
