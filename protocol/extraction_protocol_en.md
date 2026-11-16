# Extraction protocol (English translation)

> This is an English translation of the prompt used in the final extraction round (Claude Opus 5.5, June to July 2026). The model received the original Portuguese version (`extraction_protocol_pt.md`) together with each study in PDF.
>
> Notes:
> - The original protocol used Portuguese codes. In the final extraction sheet (`data/extraction.csv`), these codes were translated into English. In this translation, each Portuguese code is followed by the English code used in the sheet, in brackets, for example `EMPIRICO [EMPIRICAL]`. Codes that are the same in both languages are shown once.
> - Field names in the JSON output were also translated; the corresponding column names of the sheet are listed at the end of this file.
> - In the MLPerf Tiny reference table below, the dataset of the AD workload is given as "ToyADMOS + MIMII", as in the original prompt. MLPerf Tiny v1.3 uses only ToyADMOS (toy car); the paper uses the correct version.

```text
Read the attached paper and answer the protocol below.

=====================================================
CONTEXT AND GOAL
=====================================================
I am conducting a systematic literature review to build a catalog of candidate workloads for an expanded TinyML benchmark suite (beyond MLPerf Tiny). Any paper that presents a valid "tiny" ML/DL application is of interest, even if the paper is not about TinyML. I am also interested in what each workload requires from the hardware (numeric format, memory, type of operation); this is why block G exists.

=====================================================
DEFINITION OF "TINY" (apply strictly)
=====================================================
TINY HARDWARE: microcontrollers and low-power SoCs, without an MMU and without a general-purpose operating system (Linux/Android), with power consumption in the mW range and typically at most ~1-2 MB of on-chip SRAM. Flash or MRAM (non-volatile memory) may be larger.
Examples: Cortex-M0/M3/M4/M7/M33/M55 (STM32, nRF52, RP2040, SAMD, Apollo), ESP32/ESP8266, AVR/Arduino, PIC, microcontroller-class RISC-V (GAP8/9, PULP, VEGA), MAX78000, low-power FPGAs/ASICs dedicated to TinyML.

NON-TINY HARDWARE: Raspberry Pi (Zero, 3, 4, 5), Jetson, smartphones, PCs, GPUs/TPUs, cloud, any Cortex-A running Linux.
Borderline cases:
- Hybrid boards (e.g., Coral Dev Board Micro): count as tiny only if inference runs on the Cortex-M core, not on the Linux/Cortex-A side.
- MCU-class SoC that uses a large external memory (tens of MB) only for auxiliary data: accept it if the SoC is MCU-class and record "borderline" in obs.

TINY MODEL: a model actually deployed on tiny hardware, OR a model designed for tiny hardware with an EXPLICIT TINY TARGET in the text.
EXPLICIT TINY TARGET means one of these three things:
  (a) the name of a tiny MCU, SoC, or board;
  (b) a numeric memory, CPU, or energy limit compatible with an MCU;
  (c) a model footprint (RAM, flash, or number of parameters) compatible with an MCU.
Generic terms ("IoT devices", "tiny devices", "edge", "low-power", "low computational cost") are NOT enough.
- A model that only fits or runs on non-tiny hardware is NOT TinyML, even if the paper uses the term. E.g., a Transformer running on a Raspberry Pi 4 does not count.
- If the MCU only collects, amplifies, converts (ADC), or transmits data and inference runs on a smartphone, PC, or cloud, the model is NOT tiny.
- If the paper uses both tiny and non-tiny hardware for inference, consider and list only the tiny hardware (field F3) and record F4 = YES.

=====================================================
GENERAL RULES
=====================================================
- Rely exclusively on the text of the paper (including tables). Do not make inferences. If the information is not explicit, use "-".
- Fields with several answers: separate them with ";".
- Fields marked as CLOSED accept only the listed values, exactly as spelled. If none fits, use OUTRA/OUTRO [OTHER] and explain in "obs".
- Clearly distinguish a model that was only proposed or simulated from a model deployed on real hardware.
- When text and table disagree, use the table and record the disagreement in "obs".
- Where the field asks for EVIDENCE: a literal excerpt of the paper, at most 25 words, with the section or page.
- If DISCARD = YES (B5), fill in only blocks A and B and use "-" in the others.

=====================================================
REFERENCE: MLPerf Tiny v1.3
=====================================================
Workload                   Dataset                       Model
KWS (Keyword Spotting)     Google Speech Commands v2     DS-CNN
VWW (Visual Wake Words)    VWW (COCO person)             MobileNetV1 0.25x
IC (Image Classification)  CIFAR-10                      ResNet-8
AD (Anomaly Detection)     ToyADMOS + MIMII              Deep Autoencoder (dense)
STRM (Streaming Wake Word) Speech Commands + MUSAN       1D DS-CNN (streaming)

In terms of architecture, MLPerf Tiny covers only CNNs and a dense autoencoder, all trained off the device with inference on the device.

=====================================================
BLOCK A - IDENTIFICATION
=====================================================
A0. Publication year (year of the issue/volume; if the online publication date is in a different year, record it in obs).
A1. Authors, separated by ";".
A2. Title (original spelling of the paper).

=====================================================
BLOCK B - TYPE AND ELIGIBILITY
=====================================================
B1. PAPER_TYPE (CLOSED):
  EMPIRICO [EMPIRICAL]       - proposes and evaluates ML/DL model(s) in an application. Includes works that call themselves a "framework" but are specific to one application.
  FRAMEWORK_HW               - generic library, toolchain, accelerator, SoC, platform, or benchmark, whose main contribution is not a specific application (e.g., attention kernels for MCUs, a HW/SW platform for continual learning).
  SURVEY                     - review, tutorial, or state of the art, including from other fields (health, agriculture, industry, etc.).
  TEORICO [THEORETICAL]      - theoretical article, position paper, or proposal without experiments.

B2. DEVELOPS_MODEL (SIM/NAO/- [YES/NO/-]): does the paper develop or evaluate any ML/DL model? For SURVEY/THEORETICAL, "-".

B3. TINY_MODEL (SIM/NAO/- [YES/NO/-]): is the model tiny according to the definition above? For SURVEY/THEORETICAL, "-".

B4. SURVEY_WORKLOAD_IDEA (SIM/NAO/- [YES/NO/-]): only for SURVEY/THEORETICAL. Does the text present at least one concrete idea of an application that could be solved with embedded/tiny ML/DL? This also applies to surveys outside computing that mention a problem that could be solved with embedded ML/DL. A survey must NOT be discarded only for being a survey. For the other types, "-".

B5. DISCARD (SIM/NAO [YES/NO]), computed by this rule:
  - EMPIRICAL or FRAMEWORK_HW: YES if B2 = NO or B3 = NO; otherwise, NO.
  - SURVEY or THEORETICAL: YES if B4 = NO; otherwise, NO.

B6. DISCARD_REASON (CLOSED, only one; "-" if B5 = NO):
  D1 - The model runs only on non-tiny hardware (PC, cloud, SBC, GPU, phone) and there is no tiny version.
  D2 - The microcontroller only collects, amplifies, converts, or transmits data; inference runs elsewhere.
  D3 - Does not develop or evaluate an ML/DL model.
  D4 - Survey/theoretical without any idea of an embedded ML application or workload.
  D5 - Out of scope (no relation to embedded ML/DL).
  D6 - No deployment and no explicit tiny target (definition above).
  D7 - Retracted or duplicate paper, or inaccessible/illegible text.

B7. DISCARD_EVIDENCE: literal excerpt that supports the reason. "-" if B5 = NO.

=====================================================
BLOCK C - MLPerf Tiny
(VERY SENSITIVE. No inferences. Consider only the body of the text, not the reference list.
Look for: "MLPerf Tiny", "Tiny MLPerf", "TinyMLPerf", "MLPerf-Tiny", "MLCommons Tiny".
A mention of generic "MLPerf" only, for example MLPerf Inference or Mobile, does NOT count; record it in obs.)
Also applies to SURVEY/THEORETICAL.
=====================================================
C1. MENTIONS_MLPERF_TINY (SIM/NAO [YES/NO]). C1_EVIDENCE is mandatory if YES.

C2. USES_MLPERF_WORKLOAD (SIM/NAO/- [YES/NO/-]): does the paper explicitly state that it ran or evaluated any MLPerf Tiny workload? Using only a dataset (e.g., CIFAR-10) without stating use of the benchmark = NO. For SURVEY/THEORETICAL, "-".
    C2_WHICH: KWS;VWW;IC;AD;STRM (those that apply). C2_EVIDENCE is mandatory if YES.

C3. MENTIONS_LIMITATION (SIM/NAO [YES/NO]): does the paper point out any limitation, problem, or flaw of MLPerf Tiny?
    C3_TEXT: the limitation, in a few words. "-" if NO.
    C3_CATEGORY (CLOSED, several allowed): ESCOPO_TAREFAS [TASK_SCOPE] | MEDICAO_ENERGIA_LATENCIA [ENERGY_LATENCY_MEASUREMENT] | PREPROC_STREAMING | MATURIDADE_EVOLUCAO [MATURITY_EVOLUTION] | OUTRA [OTHER]
    C3_EVIDENCE is mandatory if YES.

=====================================================
BLOCK D - WORKLOAD
(Only EMPIRICAL/FRAMEWORK_HW. If the paper evaluates several application workloads, repeat group D for each one, at most 6. A layer or kernel microbenchmark without a dataset is not a workload. For SURVEY/THEORETICAL, "-" and fill in H2.)
=====================================================
D0. WORKLOAD_CODE (CLOSED): choose the code whose task, data type, and object/domain match the problem of the paper. Do not force a fit. If none fits, write NOVO:short_name_in_snake_case [NEW:short_name_in_snake_case].
Codes:
  IC         - Generic image classification (MLPerf Tiny)
  KWS        - Keyword spotting (MLPerf Tiny)
  VWW        - Person detection (VWW) (MLPerf Tiny)
  STRM       - Streaming wake word (MLPerf Tiny)
  HAR        - Human activity (IMU)
  IDS        - Network intrusion detection
  AD         - Anomalies in machine sounds (MLPerf Tiny)
  DIG        - Handwritten digits and characters
  GEST_IMU   - Gestures, signs, and air writing (IMU)
  ECG        - ECG classification
  AGRO_IMG   - Plant diseases, weeds, and crops
  EEG_ST     - Mental states and BCI (EEG)
  AGRO_TAB   - Precision agriculture (irrigation, soil, crops)
  VIB        - Vibration anomalies (machines, pavement)
  MAQ        - Machine state and acoustic emission
  LOC        - Indoor localization and odometry
  ENV        - Water and air quality
  BATT       - Battery health and faults
  TAB        - Generic tabular classification (UCI)
  IOT_AD     - Anomalies in IoT and industrial sensors
  OD         - Object and face detection
  DRV_IMG    - Driver state from images
  SINE       - Sine regression (didactic example)
  UAV        - Routes and risk for UAVs
  FALL       - Fall detection (IMU)
  EEG_SZ     - Epileptic seizures (EEG)
  INSP       - Visual inspection of defects and cracks
  PPG        - Stress and glucose (PPG/wearables)
  SEG        - Segmentation of roads and cracks
  AGRO_OD    - Detection of fruits and animals in the field
  DATA       - IoT data compression and management
  PC3D       - 3D point clouds (LiDAR)
  GEST_EMG   - Gestures and kinematics from EMG
  PVF        - Photovoltaic generation forecasting
  BIOSND     - Cough and heart sounds
  RADAR      - Gestures from radar
  VITAL      - Vital signs and fetal monitoring
  MASK       - Face mask use
  ENOSE      - Diagnosis with an electronic nose
  BIRD       - Bioacoustics (birdsong)
  HAR_RF     - Human activity from WiFi (CSI)
  ANIMAL     - Animal behavior (IMU + camera)
  FIRE       - Forest fire (audio + image)
  NILM       - Electrical load identification (NILM)
  PHY        - Wireless channel estimation (OFDM)
  FUEL       - Vehicle fuel consumption

D1. WORKLOAD: task + object, in a few words. E.g., "classification of plant diseases in images".

D2. DATA_TYPE (CLOSED): IMAGEM [IMAGE] | AUDIO | SERIE_TEMPORAL [TIME_SERIES] | TABULAR | NUVEM_PONTOS_3D [POINT_CLOUD_3D] | SINAL_RF_RADAR [RF_RADAR_SIGNAL] | TEXTO [TEXT] | MULTIMODAL | OUTRO [OTHER]
    Rule: describes the raw data at the input of the SYSTEM (sensor or dataset), not the feature vector that enters the model.
    TIME_SERIES = 1D signal sampled over time (IMU, ECG, EEG, vibration, voltage/current), even if the model receives features extracted from it.
    TABULAR = vector of attributes/scalars without temporal order (e.g., per-flow network traffic, impedance measured at one frequency, soil).

D3. SENSOR_SOURCE (short, standardized value): camera | microfone [microphone] | IMU | ECG | EEG | EMG | PPG | vibracao [vibration] | trafego_de_rede [network_traffic] | tensao_corrente [voltage_current] | gas | RF_WiFi | radar | LiDAR | sensores_ambientais [environmental_sensors] | sintetico [synthetic] | outro [other]

D4. TASK (CLOSED): CLASSIF_BINARIA [BINARY_CLASSIF] | CLASSIF_MULTICLASSE [MULTICLASS_CLASSIF] | REGRESSAO_PREVISAO [REGRESSION_FORECAST] | ANOMALIA [ANOMALY] | DETECCAO_OBJETOS [OBJECT_DETECTION] | SEGMENTACAO [SEGMENTATION] | CONTROLE_PLANEJAMENTO [CONTROL_PLANNING] | COMPRESSAO_DADOS [DATA_COMPRESSION] | OUTRA [OTHER]

D5. DOMAIN (CLOSED): SAUDE [HEALTH] | HUMANO_WEARABLE [HUMAN_WEARABLE] | INDUSTRIA [INDUSTRY] | AGRO_AMBIENTE [AGRI_ENVIRONMENT] | ENERGIA [ENERGY] | TRANSPORTE [TRANSPORT] | SEGURANCA [SECURITY] | COMUNICACAO [COMMUNICATION] | GENERICO [GENERIC] | OUTRO [OTHER]

(NEW_WORKLOAD relative to MLPerf Tiny must NOT be answered: it is computed by script from D0.)

=====================================================
BLOCK E - ARCHITECTURE AND PARADIGM
(Base it on the models listed in F1. Do not answer whether it is "new" relative to MLPerf Tiny; this will be computed later.)
=====================================================
E1. ARCHITECTURE_FAMILY (CLOSED, several allowed; hybrid models list ALL families present):
  CNN                                          (includes MobileNet, ResNet, DS-CNN, EfficientNet, SqueezeNet, YOLO, U-Net, 1D-CNN)
  MLP_DNN                                      (dense networks, including small linear layers used to combine outputs)
  AUTOENCODER
  RNN                                          (LSTM, GRU, FastGRNN)
  TCN
  TRANSFORMER_ATENCAO [TRANSFORMER_ATTENTION]  (includes SSM)
  GNN
  KAN
  ARVORES_ENSEMBLE [TREES_ENSEMBLE]            (Decision Tree, Random Forest, XGBoost, Isolation Forest, Bonsai)
  CLASSICO_NAO_ARVORE [CLASSIC_NON_TREE]       (SVM, SVR, KNN, Naive Bayes, linear/logistic regression, ProtoNN)
  CLUSTERING                                   (K-means, SOM, TEDA)
  HDC
  BNN_TSETLIN
  SNN
  FUZZY
  OUTRA [OTHER]

E2. PARADIGM (CLOSED, several allowed):
  INFERENCIA_OFFLINE [OFFLINE_INFERENCE]       (default: training off the device, inference on the device)
  FEDERADO [FEDERATED]
  CONTINUO_ON_DEVICE [CONTINUAL_ON_DEVICE]     (training or adaptation on the device)
  META_LEARNING
  TRANSFER_LEARNING
  ONLINE_STREAMING                             (evolving model or incremental update)
  REFORCO [REINFORCEMENT]
  NAS_AUTOML
  OUTRO [OTHER]
  Combinations are allowed. E.g., LSTM with federated learning = E1: RNN; E2: FEDERATED.

E3. ARCHITECTURE_NOTES: what is specific to the proposal, in one sentence. "-" if nothing.

=====================================================
BLOCK F - MODELS, DATASETS, HARDWARE, AND EVIDENCE
=====================================================
F1. MODELS: up to 5 main models, only those implemented for TinyML or actually deployed on tiny hardware. Do NOT list baselines, comparisons, or models that ran only on a PC/interpreter outside a TinyML context. Format "FAMILY:Name", using the codes of E1 and always the same spelling. Hybrid model: one entry with the main family (E1 lists all).
    Canonical names: MobileNetV1, MobileNetV2, MobileNetV3, ResNet-8, ResNet-18, DS-CNN, LeNet-5, SqueezeNet, EfficientNet-B0, DecisionTree, RandomForest, XGBoost, SVM, SVR, KNN, NaiveBayes, LSTM, GRU, FastGRNN, TCN, Autoencoder, MLP.
    Models named by their authors: CamelCase without spaces (e.g., TinyRadarTransformer). Unnamed: "CNN:customizada" [CNN:custom].
    E.g., "CNN:MobileNetV2; ARVORES_ENSEMBLE:RandomForest" [CNN:MobileNetV2; TREES_ENSEMBLE:RandomForest].

F2. DATASETS: all datasets used. Use the official name (e.g., "Google Speech Commands v2", "CIFAR-10"). "Próprio (nome)" or "Próprio (sem nome)" [Own (name) or Own (unnamed)] ONLY if the paper creates the dataset. A public dataset published earlier (including by the same authors) is recorded by its name, without "Own".

F3. TINY_HARDWARE: only processors (or the board, if the processor is not explicit in the text) actually used in the experiments or deployment. If only the core is reported: "Cortex-M4 (núcleo apenas)" [Cortex-M4 (core only)]. If a tiny model was developed but not deployed: exactly "Nenhum (não fizeram deploy)" [None (no deployment)].

F4. ALSO_NON_TINY_HARDWARE (SIM/NAO [YES/NO]): was inference (or the deployment latency/energy/accuracy measurements) also run on non-tiny hardware? Training on GPU/TPU/PC, model selection on a desktop, and a PC used for data acquisition do NOT count. If YES, name it in obs.

F5. TINY_EVIDENCE_LEVEL (CLOSED):
  A - real deployment on tiny hardware.
  B - no deployment, but an explicit tiny target (definition above).
  C - no deployment and no explicit tiny target (implies B3 = NO, B5 = YES, B6 = D6).

=====================================================
BLOCK G - HARDWARE CHARACTERIZATION
(Only EMPIRICAL/FRAMEWORK_HW. "-" when not explicit. Do not estimate.)
In G2 to G5 always state the SCOPE (layer, model, application cycle), the platform, and, when applicable, whether the value is MEASURED or ESTIMATED (by a tool or calculation).
=====================================================
G1. NUMERIC_FORMAT of the deployed model (CLOSED): INT8 | INT16 | FLOAT32 | FLOAT16 | BINARIO [BINARY] | MISTO [MIXED]
G2. MODEL_SIZE: parameters, MACs, and/or kB of flash, with unit.
G3. PEAK_RAM: kB (peak usage, not the capacity of the platform).
G4. LATENCY: value, unit, scope, and hardware.
G5. ENERGY: value, unit, scope, and hardware.
G6. RUNTIME (CLOSED, several allowed): TFLITE_MICRO | CMSIS_NN | X_CUBE_AI | EDGE_IMPULSE | EMLEARN | C_CUSTOMIZADO [CUSTOM_C] | OUTRO [OTHER]
    (TFLITE_MICRO includes TensorFlow Lite running on an MCU, for example on OpenMV/MicroPython. CUSTOM_C = C/assembly code written by the authors. If a third-party library not listed is used, OTHER and name it in obs.)
G7. ON_DEVICE_PREPROCESSING (CLOSED, several allowed): FFT | MFCC | FILTRAGEM [FILTERING] | EXTRACAO_FEATURES [FEATURE_EXTRACTION] | NORMALIZACAO_REDIMENSIONAMENTO [NORMALIZATION_RESIZING] | NENHUM [NONE]
    G7_INCLUDED_IN_MEASUREMENT (SIM/NAO/- [YES/NO/-]): does the reported latency/energy include the preprocessing?

=====================================================
BLOCK H - RELEVANCE
=====================================================
H1. INTEREST: why the paper is of interest to the review, in a few sentences. "-" if of little relevance.
H2. WORKLOAD_IDEAS (only included SURVEY/THEORETICAL; "-" for the others): up to 5 items in the format "application | DATA_TYPE | DOMAIN | where it appears in the text".

=====================================================
OUTPUT
=====================================================
Answer ONLY with a valid JSON block, with no text before or after it, in this format (use "-" where not applicable):

{ "A0_ano": "", "A1_autores": "", ..., "H2_ideias_workload": "", "obs": "" }
(44 fields; see the original protocol for the full list of keys.)

Also send your complete answers as a table, in which the JSON fields are the columns. You may use only one row (which represents the paper), and the questions are the columns. All 44 columns/fields must be filled in.
```

## Correspondence between JSON keys and sheet columns

| JSON key (original) | Column in `data/extraction.csv` |
|---|---|
| A0_ano | A0_year |
| A1_autores | A1_authors |
| A2_titulo | A2_title |
| B1_tipo_paper | B1_paper_type |
| B2_desenvolve_modelo | B2_develops_model |
| B3_modelo_tiny | B3_tiny_model |
| B4_survey_ideia_workload | B4_survey_workload_ideas |
| B5_descartar | B5_discard |
| B6_motivo_descarte | B6_discard_reason |
| B7_evidencia_descarte | B7_discard_evidence |
| C1_menciona_mlperf_tiny | C1_mentions_mlperf_tiny |
| C1_evidencia | C1_evidence |
| C2_usa_workload_mlperf | C2_uses_mlperf_workload |
| C2_quais | C2_which |
| C2_evidencia | C2_evidence |
| C3_menciona_limitacao | C3_mentions_limitation |
| C3_texto | C3_text |
| C3_categoria | C3_category |
| C3_evidencia | C3_evidence |
| D0_workload_codigo | D0_workload_code |
| D1_workload | D1_workload |
| D2_tipo_dado | D2_data_type |
| D3_sensor_fonte | D3_sensor_source |
| D4_tarefa | D4_task |
| D5_dominio | D5_domain |
| E1_familia_arquitetura | E1_architecture_family |
| E2_paradigma | E2_paradigm |
| E3_obs_arquitetura | E3_architecture_notes |
| F1_modelos | F1_models |
| F2_datasets | F2_datasets |
| F3_hardware_tiny | F3_tiny_hardware |
| F4_hardware_nao_tiny_tambem | F4_also_non_tiny_hardware |
| F5_nivel_evidencia_tiny | F5_tiny_evidence_level |
| G1_formato_numerico | G1_numeric_format |
| G2_tamanho_modelo | G2_model_size |
| G3_ram_pico | G3_peak_ram |
| G4_latencia | G4_latency |
| G5_energia | G5_energy |
| G6_runtime | G6_runtime |
| G7_preproc_no_dispositivo | G7_on_device_preproc |
| G7_incluido_na_medida | G7_included_in_measurement |
| H1_interesse | H1_relevance |
| H2_ideias_workload | H2_workload_ideas |
| obs | obs |

The columns `ID`, `Databases`, `A3_venue`, and `A4_doi` of the sheet were not extracted by the model; they come from the search records (see the paper).

In `H2_workload_ideas`, the data type `UNSPECIFIED` was added during the analysis for ideas whose data type is not stated in the study; these ideas are not compared with the implemented workloads.
