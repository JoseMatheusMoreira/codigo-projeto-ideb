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

`data/raw/microdados_ed_basica_2024.csv.gz`

O caminho também pode ser informado pela variável de ambiente
`CENSO_ESCOLAR_PATH`.

Foram selecionadas variáveis de identificação, rede, funcionamento, localização,
infraestrutura, tecnologia, matrículas, docentes e turmas.

### IBGE

Os arquivos foram baixados manualmente do SIDRA e ficam em `data/raw`:

- `pib_municipios_2023.csv`: tabela 5938, PIB municipal de 2023;
- `censo_2022.csv`: tabela 9514, população residente do Censo 2022.

A etapa 8 não depende de acesso à internet. Ela normaliza os nomes dos
municípios, associa os arquivos à chave municipal da base do projeto e valida
duplicidades e valores ausentes.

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

### Validação cruzada posterior

Na etapa seguinte, foram comparados quatro grupos de variáveis por validação
cruzada de cinco partes, usando apenas os 4.416 municípios de desenvolvimento:
baseline, Censo ampliado com docentes e turmas, Censo + IBGE e Censo ampliado +
IBGE. Para a Ridge, foram testados `alpha` entre 0,01 e 100, além do
HistGradientBoosting. O teste continuou intocado durante a seleção.

A configuração escolhida foi a Ridge com o grupo baseline e `alpha=10`. Na
validação cruzada, ela obteve MAE médio de 0,354 ± 0,008, RMSE médio de
0,487 ± 0,016 e R² médio de 0,700 ± 0,023. No mesmo teste de 780 municípios,
avaliado uma única vez, obteve MAE 0,360, RMSE 0,488 e R² 0,688. O resultado é
praticamente igual ao baseline anterior, mas agora há uma estimativa de
estabilidade entre diferentes partições do desenvolvimento.

As variáveis adicionais de docentes e turmas não foram selecionadas pela
validação cruzada. A inclusão de mais colunas não foi considerada suficiente
para justificar maior complexidade, mesmo quando alguma divisão isolada sugere
pequena diferença.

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

Na avaliação final da configuração escolhida, o primeiro quartil do IDEB real
teve erro médio de -0,310 e MAE 0,410, enquanto o quarto quartil teve erro
médio de 0,264 e MAE 0,409. Como o erro foi definido como real menos predito,
isso confirma a regressão à média: o modelo tende a prever acima para os
municípios de IDEB mais baixo e abaixo para os de IDEB mais alto. As diferenças
por UF foram registradas como diagnóstico, mas não foram usadas para escolher o
modelo.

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
data/raw/microdados_ed_basica_2024.csv.gz
```

Ou configure outro caminho:

```powershell
$env:CENSO_ESCOLAR_PATH = "C:\caminho\microdados_ed_basica_2024.csv.gz"
```

### 7.3 Notebooks de preparação

Execute os notebooks nesta ordem:

| Ordem | Notebook | Script principal | Resultado |
|---:|---|---|---|
| 1 | `01_preparacao_ideb_municipal.ipynb` | `src/etapa_01_preparar_ideb.py` | `ideb_municipal_2023_2025.csv` |
| 2 | `02_selecao_colunas_censo_escolar.ipynb` | `src/etapa_02_selecionar_censo.py` | Censo com colunas relevantes |
| 3 | `03_filtro_linhas_censo_escolar.ipynb` | `src/etapa_03_filtrar_censo.py` | Escolas municipais ativas com anos iniciais |
| 4 | `04_diagnostico_nulos_censo.ipynb` | `src/etapa_04_diagnosticar_nulos.py` | Perfil de nulos e consistência |
| 5 | `05_analise_zeros_doc_turmas.ipynb` | `src/etapa_05_investigar_zeros.py` | Relatório dos zeros de docentes e turmas |
| 6 | `06_tratamento_banda_larga.ipynb` | `src/etapa_06_tratar_banda_larga.py` | Censo com banda larga tratada |
| 7 | `07_agregacao_censo_municipio.ipynb` | `src/etapa_07_agregar_censo_municipio.py` | Base municipal IDEB + Censo |
| 8 | `08_integracao_ibge.ipynb` | `src/etapa_08_integrar_ibge.py` | Base municipal IDEB + Censo + IBGE |
| 9 | `09_analise_base_final.ipynb` | `src/etapa_09_analisar_base_final.py` | Relatórios e gráficos exploratórios |
| 10 | `10_modelagem_e_analise_erros.ipynb` | `src/etapa_10_treinar_modelos.py` e `src/etapa_11_comparar_modelos_erros.py` | Modelos, métricas e erros |
| 11 | `11_treinos_ampliados.ipynb` | `src/etapa_12_treinos_ampliados.py` | Testes com docentes e turmas |
| 12 | `12_validacao_cruzada.ipynb` | `src/etapa_13_validacao_cruzada.py` | Validação cruzada e avaliação final |

Os notebooks 08 a 12 podem ser usados como alternativa aos scripts das etapas
correspondentes. Cada notebook chama o script principal e organiza a conferência
dos resultados.

Se preferir executar somente os scripts, a partir da etapa 8 use:

```powershell
python src/etapa_08_integrar_ibge.py
python src/etapa_09_analisar_base_final.py
python src/etapa_10_treinar_modelos.py
python src/etapa_11_comparar_modelos_erros.py
python src/etapa_12_treinos_ampliados.py
python src/etapa_13_validacao_cruzada.py
```

Esses scripts geram as métricas, as separações amostrais, as previsões do teste,
os erros por faixa de IDEB e os maiores erros absolutos.

## 8. Arquivos principais por função

- `src/etapa_01_preparar_ideb.py`: prepara o IDEB;
- `src/etapa_02_selecionar_censo.py`: valida o Censo e seleciona colunas;
- `src/etapa_03_filtrar_censo.py`: aplica o recorte metodológico;
- `src/etapa_04_diagnosticar_nulos.py`: diagnostica nulos;
- `src/etapa_05_investigar_zeros.py`: investiga zeros de docentes e turmas;
- `src/etapa_06_tratar_banda_larga.py`: aplica o tratamento estrutural da banda larga;
- `src/etapa_07_agregar_censo_municipio.py`: agrega escolas para municípios;
- `src/etapa_08_integrar_ibge.py`: lê os arquivos do IBGE e integra os dados;
- `src/etapa_09_analisar_base_final.py`: executa a análise exploratória;
- `src/etapa_10_treinar_modelos.py`: treina e compara modelos;
- `src/etapa_11_comparar_modelos_erros.py`: compara grupos de variáveis e
  analisa os erros.
- `src/etapa_12_treinos_ampliados.py`: testa variáveis adicionais de docentes e
  turmas e compara novas famílias de regressão.
- `src/etapa_13_validacao_cruzada.py`: compara grupos e modelos por validação
  cruzada, mantém o teste separado e faz uma avaliação final única.

## 9. Próximas etapas do projeto

O pipeline inicial está funcionando, mas os resultados ainda são preliminares.
As etapas abaixo formam o plano de continuação do projeto.

### 9.1 Fixar o baseline

Registrar a configuração atual como referência: Ridge com IDEB 2023 e Censo
Escolar, `alpha=0,01`, MAE 0,360, RMSE 0,488 e R² 0,688 no teste. Toda nova
alteração deverá ser comparada com esse baseline sob o mesmo protocolo.

**Entregável:** tabela com modelo, variáveis, hiperparâmetros e métricas.

### 9.2 Usar validação cruzada — concluída

Uma única divisão pode favorecer ou prejudicar um modelo por acaso. O conjunto
de teste deve continuar separado, enquanto treino e validação passam a ser
avaliados por validação cruzada. Devem ser calculadas a média e a dispersão de
MAE, RMSE e R² entre as partes.

**Cuidado:** o teste não pode ser consultado para escolher variáveis ou
hiperparâmetros.

**Entregável:** tabela de métricas médias e desvios da validação cruzada.

Essa etapa foi implementada em `12_validacao_cruzada.ipynb`. Ela compara Ridge
com diferentes valores de `alpha` e HistGradientBoosting nos grupos baseline,
Censo ampliado, Censo + IBGE e Censo ampliado + IBGE. A seleção usa somente os
85% de desenvolvimento; o teste possui 15% dos municípios e é avaliado uma vez
após a escolha.

O teste foi conferido contra a separação anterior: os mesmos 780 municípios
foram preservados. Os arquivos principais gerados são
`validacao_cruzada_resumo.csv`, `validacao_cruzada_detalhada.csv`,
`validacao_cruzada_modelo_final.json` e os dois relatórios de erros.

### 9.3 Fazer busca sistemática de hiperparâmetros

Para a Ridge, testar diferentes valores de `alpha`, como `0,001`, `0,01`, `0,1`,
`1`, `10` e `100`. Para Random Forest e HistGradientBoosting, testar número de
árvores ou iterações, profundidade, taxa de aprendizado, tamanho das folhas e
regularização.

A escolha deve ser feita pela validação cruzada, usando RMSE como critério
principal e MAE e R² como métricas de apoio.

**Entregável:** tabela ordenada das configurações testadas e justificativa da
configuração escolhida.

### 9.4 Avaliar transformações das variáveis

PIB, população, matrículas e número de escolas possuem distribuição assimétrica.
Devem ser comparadas versões originais e transformadas com `log1p`, sempre
dentro do pipeline. A transformação pode reduzir a influência excessiva de
municípios muito grandes.

**Entregável:** comparação de desempenho e explicação da transformação adotada.

### 9.5 Investigar os maiores erros

Para os municípios com maiores erros absolutos, verificar IDEB 2023, IDEB 2025,
previsão, estado, porte da rede, proporção rural, matrículas, infraestrutura e
PIB. Também comparar erros por quartil do IDEB, UF, porte e ruralidade.

O objetivo é entender o erro, não excluir automaticamente os casos extremos.

**Entregável:** relatório com tabelas, gráficos e hipóteses sobre os padrões de
erro.

### 9.6 Revisar docentes e turmas

Confirmar no dicionário e na documentação do Censo como docentes e turmas são
declarados em escolas multisseriadas ou que atendem mais de uma etapa. Depois,
comparar: manter as variáveis fora do modelo, usar totais do Ensino Fundamental
ou aplicar uma regra específica de agregação.

A alternativa deve ser escolhida pelo significado dos dados, e não apenas pela
métrica que produzir o melhor resultado.

**Entregável:** nota metodológica e comparação com o baseline.

### 9.7 Testar a UF corretamente

A UF não deve ser convertida diretamente em número. Se for incluída, deve usar
codificação categórica, como one-hot encoding, dentro do pipeline. É necessário
verificar se o ganho representa um padrão regional ou apenas memorização de
diferenças geográficas.

**Entregável:** comparação entre modelos com e sem UF codificada.

### 9.8 Reavaliar o papel do IBGE

As três variáveis do IBGE foram testadas, mas não melhoraram a primeira Ridge.
Antes de descartá-las, testar transformações logarítmicas, PIB per capita
isolado, remoção de redundâncias e validação cruzada.

O resultado deve ser interpretado como contribuição preditiva, não como efeito
econômico causal.

**Entregável:** comparação dos grupos IDEB, Censo, IBGE e suas combinações.

### 9.9 Avaliar indicadores adicionais do INEP

Só incluir indicadores educacionais adicionais se forem confirmados o ano até
2024, a unidade de observação, a chave municipal, a cobertura dos municípios e
a ausência de informações posteriores ao período permitido. Eles devem formar
um experimento separado para não misturar granularidades incompatíveis.

**Entregável:** decisão documentada de inclusão ou exclusão, com fonte e regra
de agregação.

### 9.10 Escolher e interpretar o modelo final

O modelo final deve considerar desempenho médio, estabilidade, simplicidade,
ausência de vazamento, coerência das variáveis e facilidade de reprodução. Um
modelo ligeiramente pior, mas mais interpretável, pode ser preferível em um
projeto acadêmico.

Depois da escolha, documentar as variáveis utilizadas, o funcionamento do
modelo, os grupos em que ele erra mais e as limitações da base.

**Entregável:** configuração final, métricas, interpretação e conclusão técnica.

### 9.11 Atualizar o repositório

Ao final, atualizar os notebooks, o dicionário, as decisões metodológicas, os
resultados e as instruções de reprodução. Os dados brutos podem continuar fora
do Git, desde que as fontes oficiais e os caminhos esperados estejam descritos.

## 10. Perguntas prováveis na apresentação

### Por que o IDEB 2025 não foi usado como variável de entrada?

Porque ele é o resultado que queremos prever. Usá-lo como entrada faria o
modelo receber a própria resposta e produziria vazamento de informação.

### Por que o IDEB 2023 pode ser usado?

Porque ele é anterior ao IDEB 2025 e representa o histórico educacional do
município. Em uma previsão feita antes da divulgação de 2025, ele estaria
disponível.

### Por que a unidade de análise é o município?

Porque o alvo do projeto, o IDEB utilizado, está organizado no nível municipal.
O Censo Escolar começa no nível da escola e por isso precisou ser agregado.

### Por que foram mantidas somente escolas municipais?

Porque o objetivo é prever o IDEB das redes municipais. Misturar escolas
estaduais, privadas ou federais faria as entradas representarem uma população
distinta do alvo.

### Por que foram excluídas escolas fechadas ou sem anos iniciais?

Escolas fechadas não representam a oferta ativa de 2024. Escolas sem anos
iniciais não correspondem à etapa educacional do IDEB analisado.

### Por que a média de uma variável 0/1 virou uma proporção?

Porque a média de indicadores binários possui interpretação direta. Se três de
quatro escolas têm biblioteca, a média de `IN_BIBLIOTECA` é 0,75, ou seja, 75%
das escolas possuem esse recurso.

### Por que os dados foram agregados por município?

Para que a granularidade das entradas fosse igual à granularidade do IDEB. Sem
essa agregação, haveria várias linhas escolares para uma única observação do
alvo municipal.

### Por que `IN_BANDA_LARGA` recebeu zero nos valores nulos?

Porque todos os nulos ocorreram em escolas com `IN_INTERNET=0`, e nenhuma escola
sem internet tinha banda larga igual a 1. A regra foi estrutural, não uma
substituição pela média.

### Por que os zeros de docentes e turmas não foram imputados?

Porque eles apareciam junto com matrículas positivas e eram muito mais comuns
em escolas rurais. O padrão poderia refletir a forma de declaração de escolas
multisseriadas ou a distribuição dos registros por etapa. Imputar valores sem
confirmar a causa criaria informação artificial.

### Isso significa que os zeros são erros?

Não necessariamente. Eles foram tratados como um padrão que exige cuidado. A
decisão foi não interpretá-los automaticamente como ausência de profissionais
nem como dado ausente.

### Houve preenchimento de todos os valores nulos pela mediana?

Não. A única recodificação ocorreu em `IN_BANDA_LARGA`, com base na relação
observada com `IN_INTERNET`. Não foi aplicada imputação genérica a todas as
colunas.

### Como foi evitado o data leakage?

O IDEB 2025 foi mantido somente como alvo. Além disso, o teste ficou separado
até a avaliação final, e as transformações do pipeline são aprendidas somente
com os dados de treinamento.

### Por que o código do município não foi usado como preditor?

Porque ele é um identificador, não uma medida numérica com significado de
ordem. O código 2300001 não é necessariamente menor ou maior em termos
educacionais que o código 2300002.

### Por que o nome do município não foi usado?

Porque o nome é uma identificação textual. Usá-lo exigiria uma codificação
adicional e poderia fazer o modelo memorizar municípios em vez de aprender
padrões gerais.

### Por que o PIB per capita é chamado de aproximado?

Porque o PIB usado é de 2023 e a população é do Censo 2022. O cálculo é útil
como indicador econômico recente, mas não representa uma razão calculada com
população e PIB do mesmo ano.

### Por que os indicadores adicionais do INEP não entraram?

Porque seria necessário confirmar a unidade de observação, o ano, a chave
municipal e a regra de agregação. A primeira versão priorizou variáveis com
pipeline claro e reproduzível.

### Por que foi usada uma divisão treino/validação/teste?

O treino ajusta os modelos, a validação ajuda a escolher a configuração e o
teste fornece a avaliação final. Se o teste fosse consultado repetidamente, o
resultado final poderia ficar otimista.

### Por que usar três métricas?

MAE mostra o erro médio em pontos de IDEB. RMSE dá mais peso a erros grandes.
R² indica quanto da variação do alvo foi explicada em comparação com uma
referência simples.

### O que significa R² de 0,688?

Significa que, nesse conjunto de teste e nesse protocolo, o modelo explicou
aproximadamente 68,8% da variação observada do IDEB 2025. Não significa que
68,8% do IDEB seja causado pelas variáveis utilizadas.

### Por que a Ridge venceu os modelos de árvores?

Na primeira rodada, com as variáveis e hiperparâmetros testados, a Ridge teve o
menor RMSE na validação. Isso não prova que ela será sempre superior; uma busca
mais ampla ainda pode mudar o resultado.

### Por que o modelo tende a errar nos extremos?

Ele apresenta regressão à média: previsões para municípios muito baixos tendem
a ficar acima do valor real, enquanto previsões para municípios muito altos
tendem a ficar abaixo. Isso indica que o modelo não captura todas as diferenças
entre os casos extremos.

### O modelo demonstra que infraestrutura causa um IDEB maior?

Não. A análise é preditiva e observacional. Correlação e importância para a
previsão não demonstram causalidade.

### O resultado já é o modelo definitivo?

Ainda não. A validação cruzada e a análise inicial dos erros já foram feitas,
mas continuam recomendadas uma busca mais ampla de hiperparâmetros, testes de
transformações das variáveis e uma revisão metodológica dos indicadores de
docentes e turmas.

### Por que os dados brutos não estão no repositório público?

Porque são arquivos grandes e devem ser obtidos diretamente das fontes oficiais.
O repositório contém código, documentação e instruções para que os dados sejam
colocados localmente e o pipeline seja reproduzido.
