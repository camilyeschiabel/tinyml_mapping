# Protocolo de extração (original, em português)

> Este é o prompt usado na rodada final de extração (Claude Opus 5.5, junho a julho de 2026), no idioma original. Cada estudo foi enviado ao modelo em PDF junto com este texto.
>
> Notas:
> - Uma tradução para o inglês, com a correspondência entre os códigos deste protocolo e os da planilha final (`data/extraction.csv`), está em `extraction_protocol_en.md`.
> - Na tabela de referência do MLPerf Tiny abaixo, o dataset do workload AD aparece como "ToyADMOS + MIMII". A versão 1.3 do benchmark usa apenas o ToyADMOS (toy car); o artigo usa a versão correta. O texto foi mantido como estava no prompt.

```text
Leia o paper em anexo e responda ao protocolo abaixo.

=====================================================
CONTEXTO E OBJETIVO
=====================================================
Estou fazendo uma revisão sistemática de literatura para montar um catálogo de workloads candidatos a uma suíte de benchmark tinyML expandida (além do MLPerf Tiny). Interessa todo paper que apresente uma aplicação válida de ML/DL "tiny", mesmo que o paper não seja sobre tinyML. Também me interessa o que cada workload exige do hardware (formato numérico, memória, tipo de operação); por isso existe o bloco G.

=====================================================
DEFINIÇÃO DE "TINY" (aplique com rigor)
=====================================================
HARDWARE TINY: microcontroladores e SoCs de baixa potência, sem MMU e sem sistema operacional de propósito geral (Linux/Android), com consumo na faixa de mW e tipicamente no máximo ~1-2 MB de SRAM on-chip. Flash ou MRAM (memória não volátil) pode ser maior.
Exemplos: Cortex-M0/M3/M4/M7/M33/M55 (STM32, nRF52, RP2040, SAMD, Apollo), ESP32/ESP8266, AVR/Arduino, PIC, RISC-V de microcontrolador (GAP8/9, PULP, VEGA), MAX78000, FPGAs/ASICs dedicados a tinyML de baixa potência.

HARDWARE NÃO TINY: Raspberry Pi (Zero, 3, 4, 5), Jetson, smartphones, PCs, GPUs/TPUs, nuvem, qualquer Cortex-A com Linux.
Casos limítrofes:
- Placas mistas (ex.: Coral Dev Board Micro): conta como tiny somente se a inferência roda no núcleo Cortex-M, não no lado Linux/Cortex-A.
- SoC de classe MCU que usa memória externa grande (dezenas de MB) só para dados auxiliares: aceite se o SoC for de classe MCU e registre "limítrofe" em obs.

MODELO TINY: modelo efetivamente implantado em hardware tiny, OU modelo projetado para hardware tiny com ALVO TINY EXPLÍCITO no texto.
ALVO TINY EXPLÍCITO significa uma destas três coisas:
  (a) nome de MCU, SoC ou placa tiny;
  (b) limite numérico de memória, CPU ou energia compatível com MCU;
  (c) footprint do modelo (RAM, flash ou nº de parâmetros) compatível com MCU.
Termos genéricos ("IoT devices", "tiny devices", "edge", "low-power", "baixo custo computacional") NÃO bastam.
- Um modelo que só cabe ou roda em hardware não tiny NÃO é tinyML, mesmo que o paper use o termo. Ex.: Transformer rodando em Raspberry Pi 4 não conta.
- Se o MCU apenas coleta, amplifica, converte (ADC) ou transmite dados e a inferência ocorre em smartphone, PC ou nuvem, o modelo NÃO é tiny.
- Se o paper usa hardware tiny e não tiny na inferência, considere e liste apenas o tiny (campo F3) e registre F4 = SIM.

=====================================================
REGRAS GERAIS
=====================================================
- Baseie-se exclusivamente no texto do paper (inclusive tabelas). Não faça inferências. Se a informação não estiver explícita, use "-".
- Campos com várias respostas: separe por ";".
- Campos marcados como FECHADO aceitam somente os valores listados, exatamente com a grafia indicada. Se nenhum servir, use OUTRA/OUTRO e explique em "obs".
- Diferencie claramente modelo apenas proposto ou simulado de modelo implantado em hardware real.
- Quando texto e tabela divergirem, use a tabela e registre a divergência em "obs".
- Onde o campo pede EVIDENCIA: trecho literal do paper, no máximo 25 palavras, com a seção ou página.
- Se DESCARTAR = SIM (B5), preencha somente os blocos A e B e use "-" nos demais.

=====================================================
REFERÊNCIA: MLPerf Tiny v1.3
=====================================================
Workload                   Dataset                       Modelo
KWS (Keyword Spotting)     Google Speech Commands v2     DS-CNN
VWW (Visual Wake Words)    VWW (COCO person)             MobileNetV1 0.25x
IC (Image Classification)  CIFAR-10                      ResNet-8
AD (Anomaly Detection)     ToyADMOS + MIMII              Deep Autoencoder (denso)
STRM (Streaming Wake Word) Speech Commands + MUSAN       1D DS-CNN (streaming)

Em arquitetura, o MLPerf Tiny cobre apenas CNNs e autoencoder denso, todos com treino fora do dispositivo e inferência no dispositivo.

=====================================================
BLOCO A - IDENTIFICAÇÃO
=====================================================
A0. Ano de publicação (ano da edição/volume; se houver data de publicação online em ano diferente, registre em obs).
A1. Autores, separados por ";".
A2. Título (grafia original do paper).

=====================================================
BLOCO B - TIPO E ELEGIBILIDADE
=====================================================
B1. TIPO_PAPER (FECHADO):
  EMPIRICO      - propõe e avalia modelo(s) de ML/DL em uma aplicação. Inclui trabalhos que se chamam de "framework" mas são específicos de uma aplicação.
  FRAMEWORK_HW  - biblioteca, toolchain, acelerador, SoC, plataforma ou benchmark genérico, cuja contribuição principal não é uma aplicação específica (ex.: kernels de atenção para MCU, plataforma HW/SW de aprendizado contínuo).
  SURVEY        - revisão, tutorial ou estado da arte, inclusive de outras áreas (saúde, agro, indústria etc.).
  TEORICO       - artigo teórico, position paper ou proposta sem experimentos.

B2. DESENVOLVE_MODELO (SIM/NAO/-): desenvolve ou avalia algum modelo de ML/DL? Para SURVEY/TEORICO, "-".

B3. MODELO_TINY (SIM/NAO/-): o modelo é tiny conforme a definição acima? Para SURVEY/TEORICO, "-".

B4. SURVEY_IDEIA_WORKLOAD (SIM/NAO/-): somente para SURVEY/TEORICO. O texto apresenta ao menos uma ideia concreta de aplicação que possa ser resolvida com ML/DL embarcado/tiny? Vale também para surveys que não são de TI e mencionam um problema que poderia ser resolvido com ML/DL embarcado. Um survey NÃO deve ser descartado só por ser survey. Para os demais tipos, "-".

B5. DESCARTAR (SIM/NAO), calculado por esta regra:
  - EMPIRICO ou FRAMEWORK_HW: SIM se B2 = NAO ou B3 = NAO; caso contrário, NAO.
  - SURVEY ou TEORICO: SIM se B4 = NAO; caso contrário, NAO.

B6. MOTIVO_DESCARTE (FECHADO, um só; "-" se B5 = NAO):
  D1 - Modelo roda apenas em hardware não tiny (PC, nuvem, SBC, GPU, celular) e não há versão tiny.
  D2 - O microcontrolador só coleta, amplifica, converte ou transmite dados; a inferência ocorre fora dele.
  D3 - Não desenvolve nem avalia modelo de ML/DL.
  D4 - Survey/teórico sem nenhuma ideia de aplicação ou workload de ML embarcado.
  D5 - Fora de escopo (sem relação com ML/DL embarcado).
  D6 - Sem deploy e sem alvo tiny explícito (definição acima).
  D7 - Paper retratado, duplicado ou texto inacessível/ilegível.

B7. EVIDENCIA_DESCARTE: trecho literal que sustenta o motivo. "-" se B5 = NAO.

=====================================================
BLOCO C - MLPerf Tiny
(MUITO SENSÍVEL. Sem inferências. Considere só o corpo do texto, não a lista de referências.
Procure: "MLPerf Tiny", "Tiny MLPerf", "TinyMLPerf", "MLPerf-Tiny", "MLCommons Tiny".
Menção apenas a "MLPerf" genérico, por exemplo MLPerf Inference ou Mobile, NÃO conta; registre em obs.)
Aplica-se também a SURVEY/TEORICO.
=====================================================
C1. MENCIONA_MLPERF_TINY (SIM/NAO). C1_EVIDENCIA obrigatória se SIM.

C2. USA_WORKLOAD_MLPERF (SIM/NAO/-): o paper declara explicitamente ter executado ou avaliado algum workload do MLPerf Tiny? Usar apenas um dataset (ex.: CIFAR-10) sem declarar uso do benchmark = NAO. Para SURVEY/TEORICO, "-".
    C2_QUAIS: KWS;VWW;IC;AD;STRM (os que se aplicam). C2_EVIDENCIA obrigatória se SIM.

C3. MENCIONA_LIMITACAO (SIM/NAO): o paper aponta alguma limitação, problema ou falha do MLPerf Tiny?
    C3_TEXTO: a limitação, em poucas palavras. "-" se NAO.
    C3_CATEGORIA (FECHADO, pode marcar várias): ESCOPO_TAREFAS | MEDICAO_ENERGIA_LATENCIA | PREPROC_STREAMING | MATURIDADE_EVOLUCAO | OUTRA
    C3_EVIDENCIA obrigatória se SIM.

=====================================================
BLOCO D - WORKLOAD
(Somente EMPIRICO/FRAMEWORK_HW. Se o paper avalia vários workloads de aplicação, repita o grupo D para cada um, no máximo 6. Um microbenchmark de camada ou kernel sem dataset não é workload. Para SURVEY/TEORICO, "-" e preencha H2.)
=====================================================
D0. WORKLOAD_CODIGO (FECHADO): escolha o código cuja tarefa, tipo de dado e objeto/domínio correspondam ao problema do paper. Não force o encaixe. Se nenhum servir, escreva NOVO:nome_curto_em_snake_case.
Códigos:
  IC         - Classificação de imagens genérica (MLPerf Tiny)
  KWS        - Keyword spotting (MLPerf Tiny)
  VWW        - Detecção de pessoa (VWW) (MLPerf Tiny)
  STRM       - Streaming wake word (MLPerf Tiny)
  HAR        - Atividade humana (IMU)
  IDS        - Detecção de intrusão em redes
  AD         - Anomalia em sons de máquinas (MLPerf Tiny)
  DIG        - Dígitos e caracteres manuscritos
  GEST_IMU   - Gestos, sinais e escrita aérea (IMU)
  ECG        - Classificação de ECG
  AGRO_IMG   - Doenças de plantas, ervas daninhas e cultivos
  EEG_ST     - Estados mentais e BCI (EEG)
  AGRO_TAB   - Agricultura de precisão (irrigação, solo, culturas)
  VIB        - Anomalias em vibração (máquinas, pavimento)
  MAQ        - Estado de máquinas e emissão acústica
  LOC        - Localização indoor e odometria
  ENV        - Qualidade da água e do ar
  BATT       - Saúde e falhas de baterias
  TAB        - Classificação tabular genérica (UCI)
  IOT_AD     - Anomalias em sensores IoT e industriais
  OD         - Detecção de objetos e faces
  DRV_IMG    - Estado do motorista por imagem
  SINE       - Regressão senoidal (exemplo didático)
  UAV        - Rotas e risco para UAVs
  FALL       - Detecção de quedas (IMU)
  EEG_SZ     - Crises epilépticas (EEG)
  INSP       - Inspeção visual de defeitos e trincas
  PPG        - Estresse e glicemia (PPG/wearables)
  SEG        - Segmentação de estradas e trincas
  AGRO_OD    - Detecção de frutos e animais em campo
  DATA       - Compressão e gestão de dados IoT
  PC3D       - Nuvem de pontos 3D (LiDAR)
  GEST_EMG   - Gestos e cinemática por EMG
  PVF        - Previsão de geração fotovoltaica
  BIOSND     - Tosse e sons cardíacos
  RADAR      - Gestos por radar
  VITAL      - Sinais vitais e monitoramento fetal
  MASK       - Uso de máscara facial
  ENOSE      - Diagnóstico por nariz eletrônico
  BIRD       - Bioacústica (canto de pássaros)
  HAR_RF     - Atividade humana por WiFi (CSI)
  ANIMAL     - Comportamento animal (IMU + câmera)
  FIRE       - Incêndio florestal (áudio + imagem)
  NILM       - Identificação de cargas elétricas (NILM)
  PHY        - Estimação de canal sem fio (OFDM)
  FUEL       - Consumo de combustível veicular

D1. WORKLOAD: tarefa + objeto, em poucas palavras. Ex.: "classificação de doenças de plantas em imagens".

D2. TIPO_DADO (FECHADO): IMAGEM | AUDIO | SERIE_TEMPORAL | TABULAR | NUVEM_PONTOS_3D | SINAL_RF_RADAR | TEXTO | MULTIMODAL | OUTRO
    Regra: descreve o dado bruto na entrada do SISTEMA (sensor ou dataset), não o vetor de features que entra no modelo.
    SERIE_TEMPORAL = sinal 1D amostrado ao longo do tempo (IMU, ECG, EEG, vibração, tensão/corrente), mesmo que o modelo receba features extraídas dele.
    TABULAR = vetor de atributos/escalares sem ordem temporal (ex.: tráfego de rede por fluxo, impedância medida em uma frequência, solo).

D3. SENSOR_FONTE (valor curto e padronizado): camera | microfone | IMU | ECG | EEG | EMG | PPG | vibracao | trafego_de_rede | tensao_corrente | gas | RF_WiFi | radar | LiDAR | sensores_ambientais | sintetico | outro

D4. TAREFA (FECHADO): CLASSIF_BINARIA | CLASSIF_MULTICLASSE | REGRESSAO_PREVISAO | ANOMALIA | DETECCAO_OBJETOS | SEGMENTACAO | CONTROLE_PLANEJAMENTO | COMPRESSAO_DADOS | OUTRA

D5. DOMINIO (FECHADO): SAUDE | HUMANO_WEARABLE | INDUSTRIA | AGRO_AMBIENTE | ENERGIA | TRANSPORTE | SEGURANCA | COMUNICACAO | GENERICO | OUTRO

(WORKLOAD_NOVO em relação ao MLPerf Tiny NÃO deve ser respondido: é calculado por script a partir de D0.)

=====================================================
BLOCO E - ARQUITETURA E PARADIGMA
(Baseie-se nos modelos listados em F1. Não responda se é "novo" em relação ao MLPerf Tiny; isso será calculado depois.)
=====================================================
E1. FAMILIA_ARQUITETURA (FECHADO, pode marcar várias; modelos híbridos listam TODAS as famílias presentes):
  CNN                  (inclui MobileNet, ResNet, DS-CNN, EfficientNet, SqueezeNet, YOLO, U-Net, 1D-CNN)
  MLP_DNN              (redes densas, inclusive camadas lineares pequenas usadas para combinar saídas)
  AUTOENCODER
  RNN                  (LSTM, GRU, FastGRNN)
  TCN
  TRANSFORMER_ATENCAO  (inclui SSM)
  GNN
  KAN
  ARVORES_ENSEMBLE     (Decision Tree, Random Forest, XGBoost, Isolation Forest, Bonsai)
  CLASSICO_NAO_ARVORE  (SVM, SVR, KNN, Naive Bayes, regressão linear/logística, ProtoNN)
  CLUSTERING           (K-means, SOM, TEDA)
  HDC
  BNN_TSETLIN
  SNN
  FUZZY
  OUTRA

E2. PARADIGMA (FECHADO, pode marcar várias):
  INFERENCIA_OFFLINE   (padrão: treino fora do dispositivo, inferência no dispositivo)
  FEDERADO
  CONTINUO_ON_DEVICE   (treino ou adaptação no dispositivo)
  META_LEARNING
  TRANSFER_LEARNING
  ONLINE_STREAMING     (modelo evolutivo ou atualização incremental)
  REFORCO
  NAS_AUTOML
  OUTRO
  Combinações são permitidas. Ex.: LSTM com aprendizado federado = E1: RNN; E2: FEDERADO.

E3. OBS_ARQUITETURA: o que é específico da proposta, em uma frase. "-" se nada.

=====================================================
BLOCO F - MODELOS, DATASETS, HARDWARE E EVIDÊNCIA
=====================================================
F1. MODELOS: até 5 principais, apenas os implementados para tinyML ou efetivamente implantados em hardware tiny. NÃO liste baselines, comparações, nem modelos que só rodaram em PC/interpretador fora de um contexto tinyML. Formato "FAMILIA:Nome", usando os códigos de E1 e sempre a mesma grafia. Modelo híbrido: uma entrada com a família principal (E1 lista todas).
    Nomes canônicos: MobileNetV1, MobileNetV2, MobileNetV3, ResNet-8, ResNet-18, DS-CNN, LeNet-5, SqueezeNet, EfficientNet-B0, DecisionTree, RandomForest, XGBoost, SVM, SVR, KNN, NaiveBayes, LSTM, GRU, FastGRNN, TCN, Autoencoder, MLP.
    Modelos com nome próprio dos autores: CamelCase sem espaços (ex.: TinyRadarTransformer). Sem nome: "CNN:customizada".
    Ex.: "CNN:MobileNetV2; ARVORES_ENSEMBLE:RandomForest".

F2. DATASETS: todos os usados. Use o nome oficial (ex.: "Google Speech Commands v2", "CIFAR-10"). "Próprio (nome)" ou "Próprio (sem nome)" SOMENTE se o paper cria o dataset. Dataset público publicado antes (inclusive pelos mesmos autores) leva o nome do dataset, sem "Próprio".

F3. HARDWARE_TINY: somente processadores (ou a placa, se o processador não for explícito no texto) efetivamente usados nos experimentos ou no deploy. Se só o núcleo for informado: "Cortex-M4 (núcleo apenas)". Se desenvolveu modelo tiny mas não implantou: exatamente "Nenhum (não fizeram deploy)".

F4. HARDWARE_NAO_TINY_TAMBEM (SIM/NAO): a inferência (ou as medidas de latência/energia/acurácia de deploy) foi executada também em hardware não tiny? Treino em GPU/TPU/PC, seleção de modelo em desktop e PC usado para aquisição de dados NÃO contam. Se SIM, cite qual em obs.

F5. NIVEL_EVIDENCIA_TINY (FECHADO):
  A - deploy real em hardware tiny.
  B - sem deploy, mas com alvo tiny explícito (definição acima).
  C - sem deploy e sem alvo tiny explícito (implica B3 = NAO, B5 = SIM, B6 = D6).

=====================================================
BLOCO G - CARACTERIZAÇÃO PARA HARDWARE
(Somente EMPIRICO/FRAMEWORK_HW. "-" quando não estiver explícito. Não estime.)
Em G2 a G5 indique sempre o ESCOPO (camada, modelo, ciclo de aplicação), a plataforma e, quando for o caso, se o valor é MEDIDO ou ESTIMADO (por ferramenta ou cálculo).
=====================================================
G1. FORMATO_NUMERICO do modelo implantado (FECHADO): INT8 | INT16 | FLOAT32 | FLOAT16 | BINARIO | MISTO
G2. TAMANHO_MODELO: parâmetros, MACs e/ou kB de flash, com unidade.
G3. RAM_PICO: kB (uso de pico, não a capacidade da plataforma).
G4. LATENCIA: valor, unidade, escopo e hardware.
G5. ENERGIA: valor, unidade, escopo e hardware.
G6. RUNTIME (FECHADO, pode marcar várias): TFLITE_MICRO | CMSIS_NN | X_CUBE_AI | EDGE_IMPULSE | EMLEARN | C_CUSTOMIZADO | OUTRO
    (TFLITE_MICRO inclui TensorFlow Lite rodando em MCU, por exemplo no OpenMV/MicroPython. C_CUSTOMIZADO = código C/assembly dos próprios autores. Se usar biblioteca de terceiros não listada, OUTRO e cite em obs.)
G7. PREPROC_NO_DISPOSITIVO (FECHADO, pode marcar várias): FFT | MFCC | FILTRAGEM | EXTRACAO_FEATURES | NORMALIZACAO_REDIMENSIONAMENTO | NENHUM
    G7_INCLUIDO_NA_MEDIDA (SIM/NAO/-): a latência/energia reportada inclui o pré-processamento?

=====================================================
BLOCO H - RELEVÂNCIA
=====================================================
H1. INTERESSE: por que o paper interessa à revisão, em poucas frases. "-" se pouco relevante.
H2. IDEIAS_WORKLOAD (somente SURVEY/TEORICO incluídos; "-" nos demais): até 5 itens no formato "aplicação | TIPO_DADO | DOMINIO | onde aparece no texto".

=====================================================
SAÍDA
=====================================================
Responda SOMENTE com um bloco JSON válido, sem nenhum texto antes ou depois, neste formato (use "-" onde não se aplica):

{
"A0_ano": "",
"A1_autores": "",
"A2_titulo": "",
"B1_tipo_paper": "",
"B2_desenvolve_modelo": "",
"B3_modelo_tiny": "",
"B4_survey_ideia_workload": "",
"B5_descartar": "",
"B6_motivo_descarte": "",
"B7_evidencia_descarte": "",
"C1_menciona_mlperf_tiny": "",
"C1_evidencia": "",
"C2_usa_workload_mlperf": "",
"C2_quais": "",
"C2_evidencia": "",
"C3_menciona_limitacao": "",
"C3_texto": "",
"C3_categoria": "",
"C3_evidencia": "",
"D0_workload_codigo": "",
"D1_workload": "",
"D2_tipo_dado": "",
"D3_sensor_fonte": "",
"D4_tarefa": "",
"D5_dominio": "",
"E1_familia_arquitetura": "",
"E2_paradigma": "",
"E3_obs_arquitetura": "",
"F1_modelos": "",
"F2_datasets": "",
"F3_hardware_tiny": "",
"F4_hardware_nao_tiny_tambem": "",
"F5_nivel_evidencia_tiny": "",
"G1_formato_numerico": "",
"G2_tamanho_modelo": "",
"G3_ram_pico": "",
"G4_latencia": "",
"G5_energia": "",
"G6_runtime": "",
"G7_preproc_no_dispositivo": "",
"G7_incluido_na_medida": "",
"H1_interesse": "",
"H2_ideias_workload": "",
"obs": ""
}

Mande também suas respostas completas em formato de tabela, onde os campos do json serão as colunas. Você só pode usar uma linha (que representa o artigo) e as perguntas são as colunas. Preencha obrigatoriamente todas as 44 colunas/campos.
```
