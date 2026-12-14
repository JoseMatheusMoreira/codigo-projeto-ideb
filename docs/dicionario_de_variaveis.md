# Dicionário de variáveis

O [dicionário completo em CSV](dicionario_variaveis_completo.csv) descreve as 35 colunas da base municipal, com a origem, a unidade e a forma de agregação de cada uma.

## Fontes

| Fonte | Ano de referência | Informação |
|---|---|---|
| IDEB (INEP) | 2023 e 2025 | Notas dos anos iniciais da rede municipal |
| Censo Escolar (INEP) | 2024 | Escolas, matrículas, localização e infraestrutura |
| SIDRA (IBGE), tabela 5938 | 2023 | PIB municipal a preços correntes |
| SIDRA (IBGE), tabela 9514 | 2022 | População residente |

A [lista de arquivos brutos](../data/README.md) reúne os dados e o dicionário do Censo Escolar. A planilha do IDEB foi baixada em 15/11/2026. A leitura usa a aba `IDEB_AI_MUNICÍPIOS`, com cabeçalho na linha 10.

## Identificação e seleção dos municípios

| Coluna | Função | Tratamento |
|---|---|---|
| `CO_MUNICIPIO` | Código IBGE | Chave de integração, excluída dos preditores |
| `REDE` | Filtro | Apenas linhas da rede `Municipal` |
| `VL_OBSERVADO_2023` | IDEB histórico | Entrada dos modelos com histórico |
| `VL_OBSERVADO_2025` | IDEB observado | Alvo da regressão |

A coluna `REDE` é descartada depois do filtro. As linhas da rede `Pública` não substituem dados municipais ausentes. Nas duas notas, o símbolo `-` indica ausência. A base de modelagem inclui apenas os municípios com as duas notas disponíveis, sem imputação.

As 22 proporções municipais têm como denominador todas as escolas municipais em funcionamento com oferta dos anos iniciais no município. Cada escola tem o mesmo peso.

## Grupos de variáveis avaliados

Os notebooks 11 e 12 comparam quatro grupos de entradas.

- **`ideb_censo_baseline`**: IDEB 2023 e variáveis agregadas do Censo Escolar;
- **`ideb_censo_extra`**: baseline mais totais, médias, medianas de docentes e
  turmas e a proporção de escolas com ambos os valores zerados;
- **`ideb_censo_ibge`**: baseline mais PIB 2023, população 2022 e PIB per capita
  aproximado;
- **`ideb_censo_extra_ibge`**: combinação dos dois blocos adicionais.

No Notebook 13, a Ridge obteve seu menor RMSE médio com o grupo `ibge_log1p`. A busca do Notebook 14 incluiu também Random Forest e HistGradientBoosting. O menor RMSE médio dessa busca foi do HistGradientBoosting com `baseline_log1p`.

O modelo selecionado usa 27 entradas, o IDEB de 2023 e 26 indicadores agregados do Censo Escolar de 2024. A transformação `log1p` é aplicada ao número de escolas e ao total, à média e à mediana das matrículas. As variáveis do IBGE, de docentes e de turmas foram avaliadas separadamente e ficam fora dessa configuração.

## Recorte temporal e preparação

O ano de referência define a elegibilidade das entradas, independentemente da data de publicação. As entradas se referem a anos anteriores a 2025. O IDEB de 2025 aparece exclusivamente como alvo. Dados de aprovação e do Saeb de 2025 não integram os preditores.

A coluna `pode_entrar_X` do CSV indica quais variáveis são elegíveis nos experimentos. O grupo escolhido utiliza um subconjunto dessas variáveis. As etapas de pré-processamento que estimam parâmetros usam apenas os dados de treino em cada divisão.

## Cobertura municipal do IDEB

- Total de linhas de dados: 14.533.
- Linhas da rede `Municipal`: 5.450.
- Municípios únicos na rede municipal: 5.450.
- IDEB 2023 disponível na rede municipal: 5.241.
- IDEB 2025 disponível na rede municipal: 5.320.
- Municípios com as duas notas disponíveis para modelagem: 5.196.
- Municípios com apenas uma nota disponível: 45 com IDEB 2023 e 124 com IDEB 2025.
