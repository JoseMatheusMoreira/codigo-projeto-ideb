# Previsão do IDEB 2025

Este projeto de Reconhecimento de Padrões investiga em que medida o IDEB de
2023 e os indicadores educacionais e socioeconômicos de anos anteriores a 2025
ajudam a estimar o IDEB de 2025 dos anos iniciais das redes municipais brasileiras.
O recorte considera o ano de referência de cada indicador, independentemente
da data de divulgação.

A análise é preditiva. As associações observadas não permitem atribuir efeitos
causais à infraestrutura escolar ou ao contexto econômico.

## Dados utilizados

- IDEB municipal de 2023 e 2025, usado para criar o histórico e o alvo;
- Censo Escolar 2024, filtrado para escolas municipais ativas com anos iniciais
  e agregado para o município;
- PIB municipal de 2023 e população do Censo 2022, obtidos manualmente de
  tabelas do SIDRA/IBGE.

O alvo é `VL_OBSERVADO_2025`. O IDEB 2023 é usado como informação histórica. O
código e o nome do município servem apenas para identificação e não entram como
variáveis preditoras.

## Etapas da análise

O pipeline cobre a preparação dos dados, a análise exploratória e várias
rodadas de modelagem e avaliação:

1. preparação e filtragem do IDEB.
2. validação, seleção e filtro do Censo Escolar.
3. diagnóstico de nulos e investigação dos zeros de docentes e turmas.
4. tratamento da banda larga.
5. agregação das escolas para o nível municipal.
6. integração dos dados locais do IBGE.
7. análise exploratória da base final.
8. modelagem inicial e análise dos erros.
9. experimentos separados com docentes e turmas.
10. validação cruzada, transformações e busca de hiperparâmetros.
11. validação aninhada e análise dos erros fora da amostra.
12. comparação com a repetição direta do IDEB de 2023.

A base final possui 5.196 municípios e 35 colunas, sem duplicidades ou valores
nulos após o tratamento definido.

## Modelagem e experimentos

A comparação inicial incluiu a previsão pela média, Ridge, Random Forest e
HistGradientBoosting. Os experimentos seguintes avaliaram grupos de variáveis com Ridge e
transformações `log1p`. Docentes e turmas foram testados em grupos separados.
Essas variáveis não melhoraram as métricas de forma consistente e ficam fora
dos modelos principais.

### Modelo principal do estudo

A busca do Notebook 14 comparou 54 configurações em cinco folds. O menor RMSE
médio foi obtido por HistGradientBoosting com o grupo `baseline_log1p`: IDEB
2023 e indicadores agregados do Censo, com `log1p` aplicado ao número de escolas
e às medidas de matrículas. Docentes/turmas e variáveis do IBGE ficam fora dessa
configuração. São 27 entradas ao todo. Os parâmetros selecionados foram `max_iter=100`,
`learning_rate=0.03`, `max_leaf_nodes=15` e `l2_regularization=1`.

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Busca por validação cruzada | 0,353 ± 0,008 | 0,482 ± 0,010 | 0,706 ± 0,018 |
| Teste do modelo selecionado | 0,356 | 0,485 | 0,692 |

Os 780 municípios do teste já haviam sido avaliados em experimentos anteriores.
As métricas de teste têm caráter descritivo. O critério de seleção foi o RMSE
médio na validação cruzada.

### Validação aninhada e análise dos erros

O Notebook 15 avaliou a estabilidade da seleção nos 4.416 municípios de
desenvolvimento, com cinco divisões externas e cinco internas. Cada município
recebeu uma previsão externa (*out-of-fold*, OOF), sem participar da escolha
ou do ajuste do modelo que gerou essa previsão.

A seleção variou entre as divisões externas. O HistGradientBoosting venceu
em três e a Ridge em duas. O grupo com dados do IBGE apareceu em quatro das
cinco escolhas. As pequenas diferenças nas métricas entre configurações
não permitem concluir que um grupo de variáveis seja sempre superior.

Entre os 221 municípios com maiores erros absolutos nas previsões OOF, as medianas foram de
4 escolas e 369 matrículas. Entre os demais, foram de 7 escolas e 755 matrículas. As proporções de infraestrutura não apresentaram um
padrão uniforme. Esses resultados são descritivos e não demonstram causalidade.

Excluir as 12.013 escolas com docentes e turmas simultaneamente zerados
afetaria sobretudo as redes rurais. Entre os 5.196 municípios da modelagem,
36,3% teriam pelo menos uma proporção alterada em mais de cinco pontos
percentuais. Por isso, as escolas permanecem no cálculo dos indicadores.

### Quanto se ganha em relação à repetição do IDEB de 2023?

No Notebook 16, o **baseline histórico** repete a nota de 2023 de cada
município para estimar o IDEB de 2025. Essa regra de persistência dispensa treinamento.
A comparação usa as mesmas cinco divisões dos 4.416 municípios de desenvolvimento
e deixa de fora os 780 municípios de teste.

| Método | MAE | RMSE | R² | Redução do MAE | Redução do RMSE |
|---|---:|---:|---:|---:|---:|
| Persistência (IDEB 2023) | 0,5063 | 0,6636 | 0,4442 | — | — |
| HistGradientBoosting do Notebook 14 | 0,3533 | 0,4820 | 0,7068 | 30,21% | 27,36% |
| Seleção aninhada do Notebook 15 | 0,3534 | 0,4853 | 0,7028 | 30,20% | 26,87% |

As reduções são relativas à persistência. Os dois métodos tiveram RMSE menor
que o da persistência nas cinco divisões. O HistGradientBoosting ficou mais
próximo da nota observada em 2.932 municípios (66,39%). A seleção aninhada
melhorou a previsão em 2.948 municípios (66,76%).

As métricas da tabela foram calculadas sobre as 4.416 previsões reunidas.
Isso explica por que o RMSE do HistGradientBoosting (0,4820) difere ligeiramente
da média dos cinco RMSEs do Notebook 14 (0,4819).

O Notebook 16 reajusta a configuração fixa do HistGradientBoosting em cada
divisão. Como essas mesmas divisões orientaram a escolha dos hiperparâmetros,
a estimativa pode ser otimista. Na validação aninhada, cada divisão externa
fica fora da escolha e do ajuste do modelo que gera suas previsões.

## Organização

- `data/raw/`: arquivos brutos usados pelo pipeline;
- `data/processed/`: bases geradas durante o processamento;
- `notebooks/`: execução documentada das etapas;
- `src/`: funções de leitura, validação, tratamento e integração usadas pelos notebooks 01 a 08;
- `docs/`: dicionários de variáveis em Markdown e CSV;
- `results/`: resultados gerados localmente, ignorados pelo Git.

O [dicionário de variáveis](docs/dicionario_de_variaveis.md) descreve as fontes
e os grupos de preditores. A [tabela em CSV](docs/dicionario_variaveis_completo.csv)
detalha as 35 colunas da base municipal.

## Notebooks e etapas do pipeline

A execução segue a ordem numérica dos notebooks, com as células de cima para baixo.
Os notebooks 01 a 08 chamam as funções de `src/` automaticamente durante a preparação dos dados.

Os notebooks 09 a 16 usam a base municipal gerada no Notebook 08 e contêm o
código das próprias análises. Os notebooks 11 e 12 também leem a tabela de
escolas tratada no Notebook 06. O Notebook 16 usa as previsões externas
geradas pelo Notebook 15.

| Ordem | Notebook | Função no pipeline |
|---:|---|---|
| 1 | [`01_preparacao_ideb_municipal.ipynb`](notebooks/01_preparacao_ideb_municipal.ipynb) | Filtra a rede municipal, prepara IDEB 2023 e 2025 e verifica cobertura e chaves. |
| 2 | [`02_selecao_colunas_censo_escolar.ipynb`](notebooks/02_selecao_colunas_censo_escolar.ipynb) | Valida o formato dos microdados do Censo 2024 e seleciona as colunas necessárias. |
| 3 | [`03_filtro_linhas_censo_escolar.ipynb`](notebooks/03_filtro_linhas_censo_escolar.ipynb) | Mantém escolas municipais ativas com oferta dos anos iniciais e confere cobertura frente ao IDEB. |
| 4 | [`04_diagnostico_nulos_censo.ipynb`](notebooks/04_diagnostico_nulos_censo.ipynb) | Examina valores ausentes e relações entre variáveis para orientar o tratamento. |
| 5 | [`05_analise_zeros_doc_turmas.ipynb`](notebooks/05_analise_zeros_doc_turmas.ipynb) | Investiga escolas com docentes e turmas dos anos iniciais simultaneamente zerados. |
| 6 | [`06_tratamento_banda_larga.ipynb`](notebooks/06_tratamento_banda_larga.ipynb) | Aplica a regra estrutural para nulos de banda larga quando não há internet. |
| 7 | [`07_agregacao_censo_municipio.ipynb`](notebooks/07_agregacao_censo_municipio.ipynb) | Agrega indicadores e matrículas das escolas para o município e integra ao IDEB. |
| 8 | [`08_integracao_ibge.ipynb`](notebooks/08_integracao_ibge.ipynb) | Integra PIB 2023 e população 2022 aos municípios e calcula PIB per capita aproximado. |
| 9 | [`09_analise_base_final.ipynb`](notebooks/09_analise_base_final.ipynb) | Explora distribuições, correlações, valores atípicos e diferenças entre municípios. |
| 10 | [`10_modelagem_e_analise_erros.ipynb`](notebooks/10_modelagem_e_analise_erros.ipynb) | Compara modelos iniciais, testa grupos de variáveis com Ridge e analisa previsões e erros. |
| 11 | [`11_treinos_ampliados.ipynb`](notebooks/11_treinos_ampliados.ipynb) | Testa variáveis agregadas de docentes e turmas em experimentos separados. |
| 12 | [`12_validacao_cruzada.ipynb`](notebooks/12_validacao_cruzada.ipynb) | Compara modelos e grupos em cinco folds e avalia a configuração selecionada no conjunto de teste. |
| 13 | [`13_avaliacao_transformacoes.ipynb`](notebooks/13_avaliacao_transformacoes.ipynb) | Compara entradas originais e transformações `log1p` nas variáveis assimétricas. |
| 14 | [`14_busca_hiperparametros.ipynb`](notebooks/14_busca_hiperparametros.ipynb) | Executa uma busca ampliada de hiperparâmetros para Ridge, Random Forest e HistGradientBoosting. |
| 15 | [`15_validacao_robustez_erros.ipynb`](notebooks/15_validacao_robustez_erros.ipynb) | Avalia a estabilidade da busca com validação aninhada e compara erros em previsões OOF, sem usar o teste. |
| 16 | [`16_baseline_historico.ipynb`](notebooks/16_baseline_historico.ipynb) | Compara a repetição do IDEB de 2023 com o HistGradientBoosting e com a seleção aninhada. |

## Execução

Crie o ambiente e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m jupyterlab
```

No JupyterLab, selecione o kernel do ambiente virtual e execute os notebooks
na ordem da tabela. Os arquivos brutos estão em `data/raw/`. O Notebook 14
compara 54 configurações. O Notebook 15 executa novamente a seleção em cinco
divisões externas, com cinco divisões internas em cada uma. Ao todo são
1.350 ajustes internos (54 × 5 × 5) e cinco reajustes das configurações vencedoras.
Cada execução recalcula as previsões externas e substitui os relatórios
locais ao concluir a busca.

Para executar o Notebook 16, é preciso ter o arquivo
`results/validacao_aninhada_predicoes_oof.csv`. Se ele ainda não existir,
execute o Notebook 15 após preparar a base municipal. O Notebook 16 salva
as métricas conjuntas em `results/baseline_historico_resumo.csv` e os
resultados por divisão em `results/baseline_historico_divisoes.csv`.

As tabelas e os gráficos salvos nos notebooks permitem consultar os resultados
sem executar os treinos. Os arquivos em `results/` são gerados localmente e
ficam fora do controle de versão. A lista dos dados brutos está em
[`data/README.md`](data/README.md).
