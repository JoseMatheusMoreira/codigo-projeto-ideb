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

O pipeline está implementado da preparação dos dados até a avaliação final:

1. preparação e filtragem do IDEB;
2. validação, seleção e filtro do Censo Escolar;
3. diagnóstico de nulos e investigação dos zeros de docentes e turmas;
4. tratamento da banda larga;
5. agregação das escolas para o nível municipal;
6. integração dos dados locais do IBGE;
7. análise exploratória da base final;
8. treinamento e comparação dos modelos;
9. experimentos com docentes e turmas;
10. validação cruzada e avaliação final.

A base final possui 5.196 municípios e 35 colunas, sem duplicidades ou valores
nulos após o tratamento definido.

## Experimentos mais recentes

Foram comparados quatro grupos de variáveis:

- IDEB 2023 + Censo Escolar, usado como baseline;
- baseline + variáveis adicionais de docentes e turmas;
- baseline + variáveis do IBGE;
- baseline + docentes, turmas e IBGE.

Também foram comparados Ridge, com `alpha` entre 0,01 e 100, e
HistGradientBoosting. A validação cruzada usou cinco partes nos 4.416 municípios
de desenvolvimento. O conjunto de teste, com 780 municípios, permaneceu
separado e foi avaliado uma única vez.

Na primeira validação cruzada, a melhor configuração foi a Ridge com o grupo
baseline e `alpha=10`:

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validação cruzada | 0,354 ± 0,008 | 0,487 ± 0,016 | 0,700 ± 0,023 |
| Teste final | 0,360 | 0,488 | 0,688 |

Na rodada sem transformação, as variáveis adicionais de docentes, turmas e IBGE
não produziram ganho consistente. Por isso, o baseline foi mantido como modelo
principal naquela etapa, por ser mais simples e interpretável.

A análise de erros mostrou regressão à média: o modelo tende a prever acima do
valor real para municípios com IDEB mais baixo e abaixo do valor real para
municípios com IDEB mais alto.

Depois, foram avaliadas transformações `log1p` para variáveis assimétricas de
tamanho, matrículas, PIB e população. A configuração com menor RMSE médio foi
Ridge com `alpha=10`, dados do IBGE e `log1p` nessas variáveis:

| Avaliação | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validação cruzada | 0,353 ± 0,007 | 0,486 ± 0,015 | 0,700 ± 0,023 |
| Teste final | 0,359 | 0,488 | 0,688 |

O ganho sobre o baseline foi pequeno e não ocorreu de forma uniforme em todas
as partes da validação. Portanto, essa configuração é a candidata atual, mas a
diferença ainda não é suficiente para afirmar que o IBGE melhora robustamente o
modelo.

## Organização

- `data/raw/`: arquivos brutos usados pelo pipeline;
- `data/processed/`: bases geradas durante o processamento;
- `notebooks/`: execução documentada das etapas;
- `src/`: scripts de preparação, análise e modelagem;
- `docs/`: decisões metodológicas e dicionários de variáveis;
- `results/`: resultados gerados localmente, ignorados pelo Git.

As decisões de preparação, modelagem, limitações e resultados estão em
[`docs/decisoes_metodologicas.md`](docs/decisoes_metodologicas.md).

## Execução

Crie o ambiente e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Com os arquivos em `data/raw/`, execute os notebooks em ordem numérica. O
notebook `12_validacao_cruzada.ipynb` realiza a comparação dos modelos e o
`13_avaliacao_transformacoes.ipynb` avalia as transformações `log1p`. Também é
possível executar os scripts correspondentes em `src/`.

Os resultados são gravados em `results/` e não fazem parte do controle de
versão. Os dados brutos necessários estão descritos em `data/README.md`.
