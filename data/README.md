## Baseline Model Configuration

The project maintains separate configurations for benchmark evaluation and local pipeline smoke testing.

### Speaker Diarization

- **Pyannote 2.1:** Used as the reproduced diarization baseline for evaluation on the AMI Meeting Corpus.
- **Pyannote 3.1:** Retained for local pipeline smoke testing using `configs/ami_sample.yaml`.

This separation maintains consistency with the reproduced baseline results while allowing local testing with a compatible environment.

### Automatic Speech Recognition (ASR)

Whisper Tiny (`openai/whisper-tiny`) is configured for local smoke testing due to its lightweight architecture, fast inference, and lower computational requirements.

### Baseline Evaluation Settings

| Parameter | Configuration |
|---|---|
| Dataset | AMI Meeting Corpus |
| Evaluation split | Test |
| Audio type | Mix-Headset |
| Reference set | only_words |
| Collar | 0.0 seconds |
| Overlapping speech | Included |
| Random seed | 42 |

### Execution Environment

| Component | Benchmark environment |
|---|---|
| Platform | RunPod |
| Python | 3.9.23 |
| Pyannote.audio | 2.1.1 |
| PyTorch | 1.13.1+cu117 |
| TorchAudio | 0.13.1+cu117 |
| CUDA | 11.7 |

Local smoke testing supports CPU or CUDA execution and limits audio processing to 60 seconds by default. Benchmark evaluation uses a separate pinned GPU environment.

### Configuration Files

- `configs/ami_sample.yaml` — Local pipeline and smoke testing configuration.
- `configs/pyannote21_environment.txt` — Pinned dependencies for baseline reproduction.

These configurations support reproducibility and distinguish local functionality testing from official benchmark evaluation.
