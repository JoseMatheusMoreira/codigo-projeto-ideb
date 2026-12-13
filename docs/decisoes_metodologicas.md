# Contexto e decisões metodológicas

## Objetivo e unidade de análise

O projeto estima o IDEB 2025 dos anos iniciais das redes municipais brasileiras a partir de informações disponíveis até 2024. A unidade de análise é o município. O estudo é preditivo: os resultados não permitem atribuir efeitos causais à infraestrutura ou ao contexto econômico.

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

Os valores ausentes de banda larga ocorreram quando a escola declarou não possuir internet. Foram tratados como zero por essa regra estrutural. As contagens `QT_DOC_FUND_AI` e `QT_TUR_FUND_AI` não têm valores ausentes no arquivo filtrado.

Os zeros simultâneos dessas duas contagens foram mantidos, sem imputação e sem exclusão. Eles aparecem em 12.013 escolas (17,1% do recorte), todas com matrículas positivas nos anos iniciais; 98,2% estão em área rural. A análise de sensibilidade mostrou que excluí-las removeria 29,7% das escolas rurais e 0,7% das urbanas, afetaria 2.252 municípios e deixaria dois sem escolas. Entre os municípios restantes, cerca de 35,6% teriam ao menos uma proporção municipal alterada em mais de cinco pontos percentuais. O 95º percentil da mudança absoluta foi 30 pontos percentuais para `prop_rural` e cerca de 25–27 pontos para algumas proporções de infraestrutura. Por isso, a regra atual preserva esses registros e mantém o denominador baseado em todas as escolas elegíveis.

As variáveis adicionais de docentes e turmas — totais, médias, medianas e proporção de escolas com ambos os valores zerados — foram testadas em experimentos separados. Elas não melhoraram as métricas de forma consistente. A decisão atual é mantê-las fora dos modelos principais e não excluir as escolas com zeros simultâneos. A análise de sensibilidade é exploratória e não substitui a conferência do significado operacional das variáveis na documentação do Censo.

## Variáveis do IBGE

O PIB per capita aproximado é calculado dividindo o PIB de 2023 pela população de 2022. Como os anos de referência diferem, esse indicador é uma aproximação. As variáveis do IBGE foram comparadas com a base Censo + IDEB e não mostraram ganho uniforme.

## Protocolo de avaliação

A divisão reproduzível (`random_state=42`) contém 4.416 municípios de desenvolvimento e 780 de teste. A busca ampliada compara 54 configurações de Ridge, Random Forest e HistGradientBoosting em validação cruzada de cinco partes. O critério principal é o menor RMSE médio; o MAE e o R² também são registrados. Imputação e `log1p` são ajustados dentro dos pipelines, em cada fold de treino.

O conjunto de teste foi usado para comparar várias rodadas do projeto. As métricas nele são, portanto, descritivas e não constituem avaliações independentes. A validação aninhada do Notebook 15 utiliza somente o desenvolvimento: cinco folds externos, cada qual com seleção em cinco folds internos. A parte externa estima o desempenho do processo de seleção; cada município recebe uma previsão OOF feita sem seu próprio alvo no ajuste ou na seleção. Essa avaliação não consulta o conjunto de teste.

## Modelo principal desta versão

Pelo menor RMSE médio na busca completa, o modelo principal desta versão é HistGradientBoosting com o grupo `baseline_log1p`: IDEB 2023 e variáveis agregadas do Censo; `log1p` em número de escolas e medidas de matrículas; sem as variáveis adicionais de docentes/turmas e sem as variáveis do IBGE. Os parâmetros selecionados são `max_iter=100`, `learning_rate=0.03`, `max_leaf_nodes=15` e `l2_regularization=1.0`.

Na validação cruzada da busca, essa configuração obteve MAE 0,3533 ± 0,0076, RMSE 0,4819 ± 0,0103 e R² 0,7057 ± 0,0185. Na validação aninhada, o procedimento de seleção variou entre folds: HistGradientBoosting foi escolhido em três, Ridge em dois; o grupo com IBGE foi escolhido em quatro folds. As previsões OOF conjuntas do procedimento tiveram MAE 0,3534, RMSE 0,4853 e R² 0,7028. Essa variação mostra que diferenças pequenas entre configurações e grupos não devem ser tratadas como evidência forte de superioridade.

A avaliação da configuração selecionada no conjunto de teste foi MAE 0,3565, RMSE 0,4846 e R² 0,6917. Como esse conjunto já foi consultado em outras rodadas, os números de teste são mantidos apenas como registro descritivo; não orientaram a escolha atual.

## Erros e limitações

A análise OOF destacou os 5% maiores erros absolutos (corte de aproximadamente 0,954 ponto). Eles aparecem com mais frequência em municípios com redes menores e matrículas menores; a infraestrutura teve diferenças menos uniformes. Também há municípios em que o modelo subestima IDEB observado alto ou superestima IDEB baixo. Essas associações ajudam a localizar casos para revisão, mas não demonstram causas.

A amostra disponível e os dados agregados limitam a capacidade de representar diferenças dentro de cada município. A transformação do PIB per capita combina anos distintos, as variáveis do Censo são proporções de escolas e as diferenças de desempenho entre grupos próximos são pequenas. O modelo não deve ser interpretado como estimativa causal nem como previsão validada para anos futuros.

## Reprodução

Execute os notebooks de `notebooks/01_preparacao_ideb_municipal.ipynb` a `notebooks/15_validacao_robustez_erros.ipynb`, na ordem descrita no README. As etapas iniciais geram as bases processadas; as etapas de modelagem leem essas bases e executam experimentos próprios. O Notebook 15 recalcula a validação aninhada se os resultados locais correspondentes não estiverem disponíveis. Os arquivos da pasta `results/` são saídas locais ignoradas pelo Git; os notebooks guardam as saídas selecionadas para facilitar a leitura.
