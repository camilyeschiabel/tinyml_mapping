"""
Canonical names for datasets and processor cores, shared by
02_compare_with_mlperf_tiny.py and 03_describe_sample.py so that both scripts
count the same way.

Datasets
--------
The F2 field records each dataset as the study names it, so the same dataset
appears under several spellings ("Visual Wake Words (MS COCO)", "ImageNet-1k").
canonical_datasets() maps one F2 entry to the canonical dataset(s) it refers
to. Rules:
  - Spelling variants and subsets derived from a dataset are counted under the
    parent dataset (e.g., CIFAR2, a 2-class variant of CIFAR-10; KWS6, a
    6-keyword subset of Speech Commands). For the comparison with MLPerf Tiny
    this is conservative: it can only increase the number of studies that use
    a dataset of the suite.
  - An entry that combines two datasets counts for both (e.g., the Kaggle
    "ECG Heartbeat" compilation of MIT-BIH and PTB).
  - Datasets used only for pre-training a backbone are not counted, because
    they are not the data of the workload (is_pretraining_only()).
  - Entries that match no rule keep their own name, normalized as before.

Cores
-----
The F3 field records boards, part numbers, or cores. cores_of() infers the
processor core classes from any of them (e.g., STM32H743 -> Cortex-M7,
nRF52840 -> Cortex-M4). The result must still be checked manually; 03 writes
one row per study for this check (rq5_cores_by_study.csv).
"""

import re

# (canonical name, pattern). All patterns are applied to each entry, so an
# entry may map to more than one dataset. Order only matters for display.
DATASET_RULES = [
    ("ImageNet", r"(?<!mini-)imagenet|ilsvrc"),
    ("mini-ImageNet", r"mini-?imagenet"),
    ("CIFAR-10", r"cifar[\s-]?10(?!0)|cifar2\b"),
    ("CIFAR-100", r"cifar[\s-]?100"),
    ("MNIST", r"(?<![-\w])(?<!spoken )mnist\b"),
    ("Fashion-MNIST", r"fashion[\s-]?mnist"),
    ("Kuzushiji-MNIST", r"kuzushiji"),
    ("Spoken MNIST", r"spoken mnist"),
    ("Handwritten Digits 8x8", r"digits 8×8|digits 8x8"),
    ("Visual Wake Words", r"visual\s*wake\s*words|\bvww\b"),
    ("COCO", r"^(ms\s*)?coco\b"),
    ("Pascal VOC", r"pascal\s*voc"),
    ("WIDER FACE", r"wider\s*face"),
    ("Google Speech Commands", r"speech\s*commands"),
    ("ToyADMOS", r"toy\s*admos"),
    ("MIMII", r"\bmimii\b"),
    ("MUSAN", r"\bmusan\b"),
    ("MIT-BIH Arrhythmia", r"mit-?bih arrhythmia"),
    ("MIT-BIH Noise Stress Test", r"mit-?bih noise stress"),
    ("PTB Diagnostic ECG", r"\bptb\b"),
    ("UCI-HAR", r"uci[\s-]?har"),
    ("WISDM", r"\bwisdm\b"),
    ("PAMAP2", r"pamap2"),
    ("SisFall", r"sisfall"),
    ("TON_IoT", r"ton_?iot"),
    ("CICIDS2017", r"cicids\s*2017"),
    ("Edge-IIoTset", r"edge-?iiotset"),
    ("CWRU Bearing", r"\bcwru\b|case western"),
    ("IMS Bearing", r"\bims bearing"),
    ("Iris", r"^iris\b"),
    ("Wine", r"^wine\b"),
    ("Breast Cancer Wisconsin (Diagnostic)", r"^breast cancer"),
    ("State Farm Distracted Driver", r"state\s*farm"),
    ("LiPo batteries (Galeotti et al.)", r"galeotti"),
]

# Datasets of MLPerf Tiny v1.3, by canonical name.
MLPERF_DATASETS = ["Google Speech Commands", "Visual Wake Words", "CIFAR-10",
                   "ToyADMOS", "MUSAN"]

OWN = re.compile(r"(own|próprio|proprio)\b", re.IGNORECASE)
PRETRAINING = re.compile(r"pre-?train", re.IGNORECASE)


def split_entries(value):
    """Split a ';' list, ignoring ';' inside parentheses or brackets."""
    out, depth, cur = [], 0, ""
    for ch in value:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(depth - 1, 0)
        if ch == ";" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [e.strip() for e in out if e.strip() not in ("", "-")]


def is_own(entry):
    return bool(OWN.match(entry.strip()))


def is_pretraining_only(entry):
    return bool(PRETRAINING.search(entry))


def canonical_datasets(entry):
    """Canonical dataset name(s) for one F2 entry ([] for own datasets)."""
    entry = entry.strip()
    if is_own(entry):
        return []
    names = [name for name, rx in DATASET_RULES if re.search(rx, entry, re.IGNORECASE)]
    if names:
        return names
    # fallback: the entry's own name without a trailing version
    return [re.sub(r"\s*\(?v(?:ersion)?\s*\d+(\.\d+)?\)?$", "", entry, flags=re.IGNORECASE)]


def study_datasets(entries, count_pretraining=False):
    """Set of canonical datasets of a study, from its list of F2 entries."""
    out = set()
    for e in entries:
        if not count_pretraining and is_pretraining_only(e):
            continue
        out.update(canonical_datasets(e))
    return out


# Core classes inferred from core names, part numbers, or boards (lower case).
CORE_RULES = {
    "Arm Cortex-M0/M0+": r"cortex-?m0|rp2040|samd21|atsamr30|stm32l0|stm32g0|kl25z"
                         r"|nano 33 iot|mkr ?1010|metro m0",
    "Arm Cortex-M3": r"cortex-?m3(?!3)|stm32f1|cc2538",
    "Arm Cortex-M4": r"cortex-?m4|nrf52|nano 33 ble|nicla sense|stm32f4|stm32l4|nucleo-l4"
                     r"|stm32g4|stm32wb|stm32wl|apollo|msp432|samd51|sensortile|spresense"
                     r"|feather m4",
    "Arm Cortex-M7": r"cortex-?m7|stm32h7|stm32f7|openmv|portenta|teensy 4",
    "Arm Cortex-M33": r"cortex-?m33|stm32u5|stm32l5|rp2350|nrf53",
    "Arm Cortex-M55/M85": r"cortex-?m(55|85)|stm32n6",
    "RISC-V": r"risc-?v|pulp|gap ?[89]|vega|esp32-?c\d|gd32vf|sifive|vexriscv|rv32"
              r"|mr\. wolf|tinyvers",
    "Xtensa (ESP32, ESP32-S3, ESP8266)": r"esp ?32(?!-?c\d)|esp ?8266|esp-eye",
    "8-bit (AVR, PIC)": r"atmega|pic18|arduino uno",
    "Accelerator, ASIC, or FPGA": r"fpga|ice40|arty|asic|npu|max7800|acim|\bncp\b|comb nn"
                                  r"|accelerator|hwce",
}


def cores_of(hardware_text):
    text = hardware_text.lower()
    return [label for label, rx in CORE_RULES.items() if re.search(rx, text)]


# Hardware platforms (MCU families and boards), from the same F3 field.
# A study may use more than one platform. Boards are counted under their MCU.
PLATFORM_RULES = {
    "nRF52840 (incl. Arduino Nano 33 BLE)": r"nrf52840|nano 33 ble",
    "nRF52832": r"nrf52832",
    "ESP32 (original, Xtensa LX6)": r"esp ?32(?!-?[sc]\d)(?! ?s3)",
    "ESP32-S3": r"esp ?32-?s3",
    "ESP32-C3": r"esp32-?c3",
    "ESP8266": r"esp ?8266",
    "STM32H7 (incl. OpenMV H7, Portenta H7)": r"stm32 ?(nucleo )?h7|stm32h7|stm32h47|openmv|portenta",
    "STM32F7": r"stm32f7",
    "STM32F4": r"stm32f4|nucleo-f4",
    "STM32L4": r"stm32l4|nucleo-l4|sensortile",
    "STM32U5": r"stm32u5",
    "STM32N6": r"stm32n6",
    "RP2040 (incl. Raspberry Pi Pico)": r"rp2040|raspberry pi pico",
    "RP2350": r"rp2350",
    "SAMD21 (incl. Arduino Nano 33 IoT, MKR1010)": r"samd21|nano 33 iot|mkr ?1010",
    "ATmega (incl. Arduino Uno)": r"atmega|arduino uno",
    "GAP8/GAP9": r"gap ?[89]",
    "Other PULP SoCs (Vega, Mr. Wolf, Quentin, TinyVers)": r"vega|mr\. wolf|quentin|tinyvers",
    "Ambiq Apollo": r"apollo",
    "MAX78000": r"max7800",
    "FPGA": r"fpga|ice40|arty",
    "Custom ASIC": r"asic|comb nn",
}


def platforms_of(hardware_text):
    text = hardware_text.lower()
    return [label for label, rx in PLATFORM_RULES.items() if re.search(rx, text)]

