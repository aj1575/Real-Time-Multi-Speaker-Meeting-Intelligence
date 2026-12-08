## Baseline Model Selection and Configuration

The project maintains separate configurations for local pipeline testing and benchmark evaluation.

### Model Selection

| Component | Local Smoke Testing | Benchmark Evaluation |
|---|---|---|
| Speaker Diarization | Pyannote 3.1 | Pyannote 2.1 |
| Automatic Speech Recognition | Whisper Tiny | Whisper Large-v3 |
| Execution | CPU/CUDA | RunPod GPU |
| Audio Duration | 60 seconds | Full meeting recordings |

### Speaker Diarization

Pyannote 2.1 (`pyannote.audio==2.1.1`) is used as the official reproduced diarization baseline. Pyannote 3.1 is retained for local pipeline smoke testing to support compatibility with the local environment.

The reproduced baseline is evaluated on the AMI test split using Mix-Headset audio, a zero-second collar, and overlapping speech included in scoring.

### Automatic Speech Recognition

Whisper Tiny (`openai/whisper-tiny`) is used for lightweight local testing because of its lower computational requirements.

Whisper Large-v3 is used for benchmark transcription and speaker attribution to prioritize transcription quality. Word-level timestamps are combined with diarization segments to generate speaker-attributed transcripts.

### Reproducibility

The baseline evaluation uses a fixed random seed of 42 and a dedicated environment with pinned dependencies.

Relevant files:

- `configs/ami_sample.yaml` — Local pipeline configuration.
- `configs/pyannote21_environment.txt` — Pinned baseline dependencies.
- `docs/baseline_environment.md` — Execution environment and model compatibility details.
