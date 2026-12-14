# Dicionário de variáveis

O dicionário detalhado das colunas finais está em `docs/dicionario_variaveis_completo.csv`.
Este arquivo mantém o histórico das fontes e das regras gerais; a tabela CSV
contém uma linha por coluna efetivamente disponível na base final.

## Fontes

| Fonte | Arquivo utilizado | Ano/período | Data de download ou formato | Observações |
|---|---|---:|---|---|
| IDEB/INEP | `data/raw/ideb_anos_iniciais_municipios_2025.xlsx` | 2023/2025 | 2026-11-15 | Aba `IDEB_AI_MUNICÍPIOS`; cabeçalho na linha 10 do Excel |
| Censo Escolar/INEP | `data/raw/microdados_ed_basica_2024.csv.gz` | 2024 | Incluído no repositório | Microdados agregados para município |
| IBGE | `data/raw/pib_municipios_2023.csv` e `data/raw/censo_2022.csv` | 2022/2023 | Arquivos CSV baixados do SIDRA | PIB e população |

## Identificação, filtro e variáveis do IDEB

A coluna `REDE` é usada na seleção da rede municipal e não integra a base final. As 22 proporções municipais têm como denominador todas as escolas municipais em funcionamento com oferta dos anos iniciais no município.

| Nome da coluna | Fonte | Ano | Descrição | Tipo | Unidade | Bloco | Pode ser entrada? | Tratamento | Observações |
|---|---|---:|---|---|---|---|---|---|---|
| `CO_MUNICIPIO` | IBGE/INEP | — | Identificador do município | Numérico | código IBGE | Chave | Não | Usado somente como chave de integração | Não entra como preditor |
| `REDE` | IDEB/INEP | — | Rede de ensino | Categórica | texto | Filtro | Não | Filtrar `Municipal` | Não usar linhas `Pública` como substitutas |
| `VL_OBSERVADO_2025` | IDEB/INEP | 2025 | IDEB observado dos anos iniciais | Numérico/texto | escala IDEB | Alvo | Não | Converter `-` para ausente; não imputar | Excluir linhas sem alvo |
| `VL_OBSERVADO_2023` | IDEB/INEP | 2023 | IDEB histórico observado dos anos iniciais | Numérico/texto | escala IDEB | C | Sim | Converter `-` para ausente | Permitido por ser anterior ao alvo |

## Grupos de variáveis avaliados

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

## Verificação já realizada para o arquivo do IDEB

- Aba identificada: `IDEB_AI_MUNICÍPIOS`.
- Total de linhas de dados: 14.533.
- Linhas da rede `Municipal`: 5.450.
- Municípios únicos na rede municipal: 5.450.
- IDEB 2023 disponível na rede municipal: 5.241.
- IDEB 2025 disponível na rede municipal: 5.320.
- Para a base supervisionada com os dois IDEBs, a interseção calculada é de 5.196 municípios; há 45 municípios apenas com IDEB 2023 e 124 apenas com IDEB 2025.
