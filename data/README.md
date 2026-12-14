# Dados

Os notebooks leem os arquivos da pasta [`raw/`](raw/) diretamente do repositório.

| Arquivo | Conteúdo |
|---|---|
| [IDEB municipal](raw/ideb_anos_iniciais_municipios_2025.xlsx) | Notas de 2023 e 2025 nos anos iniciais |
| [Censo Escolar 2024](raw/microdados_ed_basica_2024.csv.gz) | Microdados das escolas em CSV compactado |
| [Dicionário do Censo Escolar](raw/dicionário_dados_educação_básica.xlsx) | Definições e códigos das variáveis |
| [PIB municipal de 2023](raw/pib_municipios_2023.csv) | Tabela 5938 do SIDRA (IBGE) |
| [População residente em 2022](raw/censo_2022.csv) | Tabela 9514 do SIDRA (IBGE) |

A variável de ambiente `CENSO_ESCOLAR_PATH` permite indicar outro caminho para os microdados do Censo Escolar. Por padrão, a leitura usa o arquivo compactado da tabela.

Os notebooks 01 a 08 gravam as bases processadas em `data/processed/`. O Notebook 08 integra os dois arquivos do IBGE e gera `base_ideb_censo_ibge_2024.csv`, a base municipal usada na análise exploratória e na modelagem.
