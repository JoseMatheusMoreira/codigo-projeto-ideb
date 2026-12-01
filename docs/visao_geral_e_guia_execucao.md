# Visão geral do projeto e guia de execução

## 1. Objetivo

O projeto investiga se é possível prever o IDEB 2025 dos anos iniciais das
redes municipais brasileiras usando informações disponíveis até 2024.

A pergunta principal é:

> Informações históricas do IDEB, características das escolas e condições
> municipais ajudam a prever o IDEB 2025?

O projeto é uma simulação retrospectiva. O IDEB 2025 é utilizado somente como
variável-alvo para avaliação. Ele não entra como variável de entrada.

A unidade final de análise é o município: cada linha da base final representa
um município, e não uma escola.

## 2. Fontes dos dados

### IDEB

Arquivo municipal do IDEB fornecido para o projeto, com resultados de 2023 e
2025 para diferentes redes. O arquivo deve ser colocado em:

`data/raw/ideb_anos_iniciais_municipios_2025.xlsx`

As principais colunas são:

- `CO_MUNICIPIO`: código do município;
- `REDE`: rede de ensino;
- `VL_OBSERVADO_2023`: IDEB observado em 2023;
- `VL_OBSERVADO_2025`: IDEB observado em 2025.

### Censo Escolar

Microdados da Educação Básica do Censo Escolar 2024, do INEP. O arquivo
principal deve ser colocado em:

`data/raw/microdados_ed_basica_2024.csv`

O caminho também pode ser informado pela variável de ambiente
`CENSO_ESCOLAR_PATH`.

Foram selecionadas variáveis de identificação, rede, funcionamento, localização,
infraestrutura, tecnologia, matrículas, docentes e turmas.

### IBGE

Os dados são consultados pela API pública do SIDRA:

- tabela 5938: PIB municipal de 2023;
- tabela 9514: população residente do Censo 2022.

O PIB per capita criado no projeto é aproximado, pois combina PIB de 2023 com
população de 2022.

## 3. Preparação e decisões sobre os dados

### IDEB

O pipeline lê o Excel usando o cabeçalho da linha 10, mantém apenas a rede
municipal, padroniza o código municipal, converte os valores numéricos e remove
municípios sem IDEB 2023 ou sem IDEB 2025.

Resultado: 5.196 municípios com os dois anos disponíveis.

`VL_OBSERVADO_2023` é uma entrada histórica e `VL_OBSERVADO_2025` é o alvo.

### Censo Escolar

O arquivo original possui 215.545 escolas e 426 colunas. Antes do filtro, foram
verificados separador, codificação, ano, chaves, duplicidades e valores válidos
das colunas de controle.

Foram mantidas escolas que atendem simultaneamente a:

```text
TP_DEPENDENCIA = 3
TP_SITUACAO_FUNCIONAMENTO = 1
IN_FUND_AI = 1
```

Essas condições representam, respectivamente, rede municipal, escola em
funcionamento e oferta dos anos iniciais. O recorte resulta em 70.306 escolas,
abrangendo todos os 5.196 municípios da base do IDEB.

### Nulos de banda larga

Os 10.177 nulos de `IN_BANDA_LARGA` ocorreram exclusivamente quando
`IN_INTERNET=0`. Por isso, foram convertidos para zero por uma regra estrutural
de não aplicabilidade, e não por imputação estatística.

### Zeros em docentes e turmas

Em 12.013 escolas, `QT_DOC_FUND_AI` e `QT_TUR_FUND_AI` eram simultaneamente
zero, apesar de haver matrículas nos anos iniciais. O padrão era concentrado em
escolas rurais e pequenas e poderia estar relacionado à forma de declaração de
escolas multisseriadas ou à contabilização por etapa.

Como a causa não foi estabelecida com segurança, os zeros foram mantidos, não
foram transformados em nulos e não foram imputados. As duas variáveis ficaram
fora da primeira agregação municipal.

### Agregação para o município

O Censo Escolar é escolar, enquanto o IDEB é municipal. As regras usadas foram:

- variáveis `IN_*`: média de indicadores 0/1, interpretada como proporção de
  escolas com o recurso;
- localização: proporção de escolas rurais ou em localização diferenciada;
- `CO_ENTIDADE`: contagem de escolas únicas;
- `QT_MAT_FUND_AI`: total, média e mediana das matrículas.

### IBGE

O PIB e a população são integrados pelo código municipal. A variável criada é:

```text
PIB_PER_CAPITA_2023_APROX = PIB_2023_mil_reais * 1000 / POPULACAO_2022
```

Na base do projeto, a integração não removeu nenhum dos 5.196 municípios.

## 4. Análises realizadas

Na base final foram verificadas:

- quantidade de linhas e colunas;
- duplicidades municipais;
- valores nulos;
- estatísticas descritivas;
- distribuição do IDEB 2025;
- correlações de Pearson e Spearman;
- diferenças entre estados;
- valores extremos pelo intervalo interquartil;
- possíveis variáveis posteriores a 2024.

A base final possui 5.196 municípios, 35 colunas, nenhuma duplicidade e nenhum
valor nulo.

O IDEB 2025 apresentou média aproximada de 6,19, com valores entre 3,3 e 10,0.
O IDEB 2023 apresentou correlação de Spearman aproximada de 0,835 com o IDEB
2025.

Os valores extremos foram apenas sinalizados. Nenhuma linha foi removida
automaticamente, pois um valor extremo pode representar um município real.

## 5. Modelagem inicial

Os municípios foram divididos em:

- 70% para treinamento: 3.637 municípios;
- 15% para validação: 779 municípios;
- 15% para teste: 780 municípios.

Foi utilizado `random_state=42`. O teste ficou separado até a avaliação final.

Foram comparados:

- baseline da média;
- Ridge;
- Random Forest;
- HistGradientBoosting.

A imputação e a padronização foram colocadas dentro de pipelines para reduzir o
risco de data leakage.

Na validação, os resultados foram:

| Modelo | RMSE | MAE | R² |
|---|---:|---:|---:|
| Ridge | 0,519 | 0,370 | 0,706 |
| HistGradientBoosting | 0,521 | 0,372 | 0,705 |
| Random Forest | 0,522 | 0,377 | 0,703 |
| Baseline da média | 0,958 | 0,732 | aproximadamente 0 |

A melhor configuração inicial foi a Ridge utilizando o IDEB 2023 e as variáveis
do Censo Escolar. No teste, ela obteve:

- MAE: 0,360;
- RMSE: 0,488;
- R²: 0,688.

Os dados do IBGE foram testados, mas não melhoraram o resultado nessa primeira
configuração. Isso não significa que sejam irrelevantes; apenas não produziram
ganho nessa rodada.

## 6. Análise dos erros

Foi definido:

```text
erro = IDEB real - IDEB predito
```

Erro positivo indica subestimação; erro negativo indica superestimação.

O modelo apresentou tendência de regressão à média: superestimou parte dos
municípios com IDEB baixo e subestimou parte dos municípios com IDEB alto.
Também foram produzidas análises por faixa do IDEB, por estado e pelos maiores
erros absolutos.

## 7. Ordem de execução

### 7.1 Preparação do ambiente

No PowerShell, dentro da pasta do repositório:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se a ativação do ambiente for bloqueada, use diretamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 7.2 Organização dos arquivos de entrada

Coloque o Excel do IDEB em:

```text
data/raw/ideb_anos_iniciais_municipios_2025.xlsx
```

Coloque o microdado principal do Censo em:

```text
data/raw/microdados_ed_basica_2024.csv
```

Ou configure outro caminho:

```powershell
$env:CENSO_ESCOLAR_PATH = "C:\caminho\microdados_ed_basica_2024.csv"
```

### 7.3 Notebooks de preparação

Execute os notebooks nesta ordem:

| Ordem | Notebook | Script principal | Resultado |
|---:|---|---|---|
| 1 | `01_preparacao_ideb_municipal.ipynb` | `src/preparar_ideb.py` | `ideb_municipal_2023_2025.csv` |
| 2 | `02_selecao_colunas_censo_escolar.ipynb` | `src/filtrar_censo_escolar.py` | Censo com colunas relevantes |
| 3 | `03_filtro_linhas_censo_escolar.ipynb` | `src/filtrar_linhas_censo_escolar.py` | Escolas municipais ativas com anos iniciais |
| 4 | `04_diagnostico_nulos_censo.ipynb` | `src/analisar_nulos_censo.py` | Perfil de nulos e consistência |
| 5 | `05_analise_zeros_doc_turmas.ipynb` | `src/investigar_zeros_doc_turmas.py` | Relatório dos zeros de docentes e turmas |
| 6 | `06_tratamento_banda_larga.ipynb` | `src/tratar_banda_larga.py` | Censo com banda larga tratada |
| 7 | `07_agregacao_censo_municipio.ipynb` | `src/agregar_censo_municipio.py` | Base municipal IDEB + Censo |
| 8 | — | `src/baixar_integrar_ibge.py` | Base municipal IDEB + Censo + IBGE |

O script da etapa 8 deve ser executado depois do notebook 07:

```powershell
python src/baixar_integrar_ibge.py
```

### 7.4 Análise exploratória

Depois que `base_ideb_censo_ibge_2024.csv` existir, execute:

```powershell
python src/analisar_base_final.py
```

Esse script gera tabelas, um relatório JSON e gráficos na pasta `results/`.

### 7.5 Modelagem inicial

Execute primeiro a comparação dos modelos:

```powershell
python src/treinar_modelos_iniciais.py
```

Depois execute a comparação dos grupos de variáveis e a análise dos erros:

```powershell
python src/comparar_variaveis_analisar_erros.py
```

Esses scripts geram as métricas, as separações amostrais, as previsões do teste,
os erros por faixa de IDEB e os maiores erros absolutos.

## 8. Arquivos principais por função

- `src/preparar_ideb.py`: prepara o IDEB;
- `src/filtrar_censo_escolar.py`: valida o Censo e seleciona colunas;
- `src/filtrar_linhas_censo_escolar.py`: aplica o recorte metodológico;
- `src/analisar_nulos_censo.py`: diagnostica nulos;
- `src/investigar_zeros_doc_turmas.py`: investiga zeros de docentes e turmas;
- `src/tratar_banda_larga.py`: aplica o tratamento estrutural da banda larga;
- `src/agregar_censo_municipio.py`: agrega escolas para municípios;
- `src/baixar_integrar_ibge.py`: consulta e integra o IBGE;
- `src/analisar_base_final.py`: executa a análise exploratória;
- `src/treinar_modelos_iniciais.py`: treina e compara modelos;
- `src/comparar_variaveis_analisar_erros.py`: compara grupos de variáveis e
  analisa os erros.

## 9. Próximas etapas do projeto

O pipeline inicial está funcionando, mas os resultados ainda são preliminares.
As próximas melhorias recomendadas são:

1. usar validação cruzada no conjunto de treinamento;
2. testar hiperparâmetros de maneira sistemática;
3. avaliar transformações para PIB, população e matrículas;
4. investigar os maiores erros;
5. revisar a possível inclusão de docentes e turmas;
6. testar a inclusão adequada da UF;
7. consolidar o modelo final e a conclusão técnica.
