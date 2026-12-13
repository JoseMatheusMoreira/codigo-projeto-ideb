# Dados

Os arquivos brutos necessários para esta versão do projeto estão incluídos no
repositório. Os arquivos são versionados diretamente, sem Git LFS.

Arquivos incluídos:

- `data/raw/ideb_anos_iniciais_municipios_2025.xlsx`;
- `data/raw/microdados_ed_basica_2024.csv.gz` — microdados compactados;
- `data/raw/dicionário_dados_educação_básica.xlsx`;
- `data/raw/pib_municipios_2023.csv` — tabela 5938 do SIDRA;
- `data/raw/censo_2022.csv` — tabela 9514 do SIDRA.

O microdado principal do Censo pode ser substituído por outro arquivo usando a
variável de ambiente `CENSO_ESCOLAR_PATH`. Os arquivos processados serão
gravados em `data/processed/`.

Os dados do IBGE são lidos diretamente dos dois CSVs baixados. Não é necessário
acesso à API para executar a etapa de integração.

A base municipal final usada nos testes locais é gerada pelo pipeline e não deve
ser editada manualmente.
