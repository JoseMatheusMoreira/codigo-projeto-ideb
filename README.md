# Previsão do IDEB 2025

Projeto de Reconhecimento de Padrões que investiga se informações disponíveis
até 2024 ajudam a prever o IDEB 2025 dos anos iniciais das redes municipais
brasileiras.

O projeto tem finalidade preditiva: o resultado não deve ser interpretado como
uma relação causal entre infraestrutura, contexto econômico e desempenho
escolar.

## Dados utilizados

- IDEB municipal de 2023 e 2025, usado para criar o histórico e o alvo;
- Censo Escolar 2024, filtrado para escolas municipais ativas com anos iniciais
  e agregado para o município;
- PIB municipal de 2023 e população do Censo 2022, obtidos manualmente de
  tabelas do SIDRA/IBGE.

O alvo é `VL_OBSERVADO_2025`. O IDEB 2023 é usado como informação histórica. O
código e o nome do município servem apenas para identificação e não entram como
variáveis preditoras.

## Estado atual do pipeline

O pipeline cobre a preparação dos dados, a análise exploratória e várias
rodadas de modelagem e avaliação:

1. preparação e filtragem do IDEB;
2. validação, seleção e filtro do Censo Escolar;
3. diagnóstico de nulos e investigação dos zeros de docentes e turmas;
4. tratamento da banda larga;
5. agregação das escolas para o nível municipal;
6. integração dos dados locais do IBGE;
7. análise exploratória da base final;
8. treinamento e comparação dos modelos;
9. experimentos com docentes e turmas;
10. validação cruzada e avaliação das configurações selecionadas.

A base final possui 5.196 municípios e 35 colunas, sem duplicidades ou valores
nulos após o tratamento definido.

## Modelagem e experimentos

Foram comparados quatro grupos de variáveis:

- IDEB 2023 + Censo Escolar, usado como baseline;
- baseline + variáveis adicionais de docentes e turmas;
- baseline + variáveis do IBGE;
- baseline + docentes, turmas e IBGE.

Também foram comparados Ridge, com `alpha` entre 0,01 e 100, e
HistGradientBoosting. A validação cruzada usou cinco partes nos 4.416 municípios
de desenvolvimento. O conjunto de teste, com 780 municípios, não participou do
ajuste nem da seleção dos modelos. Ele foi reutilizado para avaliar a
configuração selecionada em rodadas distintas; por isso, as métricas de teste
servem como comparação descritiva e não como avaliações independentes.

Na modelagem inicial, o notebook 10 compara o baseline da média, Ridge, Random
Forest e HistGradientBoosting. Em seguida, compara grupos de variáveis e valores
de `alpha` para Ridge, selecionando configurações pela validação. O notebook
também mostra os resultados no teste e analisa os erros por faixa de IDEB, UF e
municípios com maiores desvios.

Na validação cruzada posterior, a melhor configuração foi a Ridge com o grupo
baseline e `alpha=10`:

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validação cruzada | 0,354 ± 0,008 | 0,487 ± 0,016 | 0,700 ± 0,023 |
| Teste nesta rodada | 0,360 | 0,488 | 0,688 |

Na rodada sem transformação, as variáveis adicionais de docentes, turmas e IBGE
não produziram ganho consistente. Por isso, o baseline foi mantido como modelo
principal naquela etapa, por ser mais simples e interpretável.

A análise de erros mostrou regressão à média: o modelo tende a prever acima do
valor real para municípios com IDEB mais baixo e abaixo do valor real para
municípios com IDEB mais alto.

Depois, foram avaliadas transformações `log1p` para variáveis assimétricas de
tamanho, matrículas, PIB e população. A configuração com menor RMSE médio nessa
rodada foi Ridge com `alpha=10`, dados do IBGE e `log1p` nessas variáveis:

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validação cruzada | 0,353 ± 0,007 | 0,486 ± 0,015 | 0,700 ± 0,023 |
| Teste nesta rodada | 0,359 | 0,488 | 0,688 |

O ganho sobre o baseline foi pequeno e não ocorreu de forma uniforme em todas
as partes da validação. Por isso, a configuração foi tratada como candidata,
sem evidência forte de que o IBGE melhorasse o modelo.

### Busca ampliada de hiperparâmetros

O notebook `14_busca_hiperparametros.ipynb` executa a busca ampliada diretamente
em suas células: apresenta a preparação dos dados, as grades de parâmetros, a
validação cruzada, a seleção e a avaliação no teste. Compara 54 configurações de
Ridge, Random Forest e HistGradientBoosting em duas versões das entradas:
baseline com `log1p` e baseline acrescido de variáveis do IBGE com `log1p`.

A melhor configuração pela validação foi HistGradientBoosting com o baseline
transformado: 100 iterações, `learning_rate=0,03`, até 15 folhas e
`l2_regularization=1`. O resultado foi:

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validação cruzada | 0,353 ± 0,008 | 0,482 ± 0,010 | 0,706 ± 0,018 |
| Teste nesta rodada | 0,356 | 0,485 | 0,692 |

O RMSE no teste foi ligeiramente menor que o da Ridge da rodada anterior
(0,485 contra 0,488). Essa comparação é preliminar: a busca usa um único
protocolo de divisão, os hiperparâmetros avaliados cobrem uma grade limitada e
o mesmo conjunto de teste já foi consultado em outras rodadas.

## Organização

- `data/raw/`: arquivos brutos usados pelo pipeline;
- `data/processed/`: bases geradas durante o processamento;
- `notebooks/`: execução documentada das etapas;
- `src/`: scripts de preparação, análise e modelagem;
- `docs/`: decisões metodológicas e dicionários de variáveis;
- `results/`: resultados gerados localmente, ignorados pelo Git.

As decisões de preparação, modelagem, limitações e resultados estão em
[`docs/decisoes_metodologicas.md`](docs/decisoes_metodologicas.md).

## Notebooks e etapas do pipeline

Execute os notebooks na ordem abaixo. Os primeiros preparam as bases; os
últimos fazem análise exploratória, modelagem e experimentos.

| Ordem | Notebook | Função no pipeline |
|---:|---|---|
| 1 | `01_preparacao_ideb_municipal.ipynb` | Filtra a rede municipal, prepara IDEB 2023 e 2025 e verifica cobertura e chaves. |
| 2 | `02_selecao_colunas_censo_escolar.ipynb` | Valida o formato dos microdados do Censo 2024 e seleciona as colunas necessárias. |
| 3 | `03_filtro_linhas_censo_escolar.ipynb` | Mantém escolas municipais ativas com oferta dos anos iniciais e confere cobertura frente ao IDEB. |
| 4 | `04_diagnostico_nulos_censo.ipynb` | Examina valores ausentes e relações entre variáveis para orientar o tratamento. |
| 5 | `05_analise_zeros_doc_turmas.ipynb` | Investiga escolas com docentes e turmas dos anos iniciais simultaneamente zerados. |
| 6 | `06_tratamento_banda_larga.ipynb` | Aplica a regra estrutural para nulos de banda larga quando não há internet. |
| 7 | `07_agregacao_censo_municipio.ipynb` | Agrega indicadores e matrículas das escolas para o município e integra ao IDEB. |
| 8 | `08_integracao_ibge.ipynb` | Integra PIB 2023 e população 2022 aos municípios e calcula PIB per capita aproximado. |
| 9 | `09_analise_base_final.ipynb` | Explora distribuições, correlações, valores atípicos e diferenças entre municípios. |
| 10 | `10_modelagem_e_analise_erros.ipynb` | Compara modelos iniciais, testa grupos de variáveis com Ridge e analisa previsões e erros. |
| 11 | `11_treinos_ampliados.ipynb` | Testa variáveis agregadas de docentes e turmas em experimentos separados. |
| 12 | `12_validacao_cruzada.ipynb` | Compara modelos e grupos em cinco folds e avalia a configuração selecionada no conjunto de teste. |
| 13 | `13_avaliacao_transformacoes.ipynb` | Compara entradas originais e transformações `log1p` nas variáveis assimétricas. |
| 14 | `14_busca_hiperparametros.ipynb` | Executa uma busca ampliada de hiperparâmetros para Ridge, Random Forest e HistGradientBoosting. |

## Execução

Crie o ambiente e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Com os arquivos em `data/raw/`, execute os notebooks na ordem da tabela. O
notebook 14 contém a busca de hiperparâmetros em suas próprias células.

Os resultados são gravados em `results/` e não fazem parte do controle de
versão. Os dados brutos necessários estão descritos em `data/README.md`.
