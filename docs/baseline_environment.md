# Baseline Execution Environment

## 1. Overview

Separate execution environments are maintained for local pipeline testing, diarization benchmark reproduction, and ASR evaluation to avoid dependency conflicts and ensure reproducibility.

## 2. Environment Comparison

| Component | Local Smoke Testing | Diarization Benchmark | ASR Benchmark |
|---|---|---|---|
| Platform | Local machine | RunPod | RunPod |
| Device | CPU/CUDA | NVIDIA RTX 4090 | NVIDIA RTX 4090 |
| Diarization | Pyannote 3.1 | Pyannote 2.1 | Saved baseline RTTM |
| ASR | Whisper Tiny | Not applicable | Whisper Large-v3 |
| Python | Local environment | 3.9.23 | 3.10.22 |
| PyTorch | Local compatible version | 1.13.1+cu117 | 2.1.1+cu121 |
| CUDA build | Device dependent | 11.7 | 12.1 |
| Audio duration | 60 seconds | Full meetings | Full meetings |

## 3. Local CPU Testing

Local smoke testing uses `configs/ami_sample.yaml` with Pyannote 3.1 and Whisper Tiny. Audio processing is limited to 60 seconds by default to reduce computational requirements and verify pipeline functionality.

Local smoke-test results are not treated as official benchmark results.

## 4. GPU Benchmark Evaluation

The reproduced diarization baseline uses Pyannote 2.1.1 in a dedicated environment with pinned dependencies.

The ASR evaluation uses Whisper Large-v3 and saved diarization outputs to perform transcription and speaker attribution.

The RTX 4090 is the hardware associated with the reported notebook benchmark runs.

## 5. Reproducibility

- Fixed random seed: 42.
- Official AMI test split.
- Mix-Headset audio for baseline reproduction.
- Zero-second diarization scoring collar.
- Overlapping speech included in DER calculation.
- Dependencies recorded in `configs/pyannote21_environment.txt`.

The separate environments preserve compatibility with the reproduced baseline while supporting local pipeline development and benchmark ASR evaluation.
