# Data extraction form

Summary of the data extraction form used in the mapping study, organized in the blocks of the protocol, with the possible values of each field and the research questions (RQs) it answers. The full instructions given to the language model are in [`extraction_protocol_en.md`](extraction_protocol_en.md) (English translation) and [`extraction_protocol_pt.md`](extraction_protocol_pt.md) (Portuguese original).

Block D is filled once per workload, with up to six workloads per study, and the other blocks are filled once per study. For excluded studies, only blocks A and B are filled.

| Block | Fields and values | RQ |
|---|---|---|
| **A. Identification** | Year; authors; title | RQ1 |
| | Source database(s); venue; publisher; peer-reviewed or not (from the search records) | RQ1 |
| **B. Type and eligibility** | Study type: empirical; framework or hardware; survey; theoretical | RQ1, RQ2 |
| | Develops or evaluates an ML model; model is tiny (empirical and framework or hardware) | RQ2 |
| | Presents a workload idea (surveys and theoretical studies) | RQ2 |
| | Excluded or not; exclusion reason (D1–D7); literal evidence | RQ2 |
| **C. MLPerf Tiny** | Mentions the benchmark, with literal evidence | RQ6 |
| | Uses its workloads (KWS; VWW; IC; AD; STRM), with literal evidence | RQ6 |
| | Reports limitations: task scope; energy and latency measurement; preprocessing and streaming; maturity and evolution; other, with literal evidence | RQ6 |
| **D. Workload** | Catalog code or `NEW:`; description | RQ3 |
| | Data type: image; audio; time series; tabular; 3D point cloud; RF or radar; text; multimodal; other | RQ3 |
| | Sensor source: standardized by sensor or acquisition mechanism | RQ3 |
| | Task: binary classification; multiclass; regression and forecasting; anomaly detection; object detection; segmentation; control and planning; compression; other | RQ3 |
| | Domain: health; wearables; industry; agriculture and environment; energy; transportation; security; communication; generic; other | RQ3 |
| **E. Architecture and paradigm** | Architecture family: CNN; dense; autoencoder; RNN; TCN; transformer and attention; GNN; KAN; trees and ensembles; non-tree classical; clustering; hyperdimensional computing; binary neural networks and Tsetlin machines; SNN; fuzzy; other | RQ4 |
| | Learning paradigm: offline inference; federated; continual or on-device adaptation; meta-learning; transfer; online or incremental; reinforcement; NAS or AutoML; other | RQ4 |
| | Notes on what is specific to the proposed architecture | RQ4 |
| **F. Models, datasets, and hardware** | Models: up to 5 main models, standardized name and family | RQ4 |
| | Datasets: official name; own dataset | RQ3 |
| | Tiny hardware: board or processor; core only; not deployed | RQ5 |
| | Inference also on non-tiny hardware | RQ5 |
| | Evidence level: A (deployed); B (explicit tiny target); C (no evidence) | RQ2 |
| **G. Hardware characterization** | Numeric format: INT8; INT16; FLOAT16; FLOAT32; binary; mixed; other | RQ5 |
| | Model size (parameters, MACs, flash); peak RAM; latency; energy; each with unit, scope, platform, and measured or estimated | RQ5 |
| | Runtime: TFLite Micro; CMSIS-NN; X-CUBE-AI; Edge Impulse; EMLearn; custom code (C or assembly); other | RQ5 |
| | On-device preprocessing: FFT; MFCC; filtering; feature extraction; normalization or resizing; none; included in measurements or not | RQ5 |
| **H. Relevance** | Interest of the study for the mapping (free text) | – |
| | Workload ideas (surveys and theoretical studies): up to 5, with application, data type, domain, and location in text | RQ7 |

The columns of `data/extraction.csv` follow these blocks; the correspondence between the field names of the protocol and the column names of the sheet is given at the end of `extraction_protocol_en.md`.
