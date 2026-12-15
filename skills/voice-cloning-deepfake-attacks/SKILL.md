---
name: voice-cloning-deepfake-attacks
description: "Voice/deepfake: cloning pipeline, detection, defense demo"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [voice-cloning, tts, deepfake-detection, liveness, watermarking, defense-eval]
    related_skills: [llm-app-pentest, malware-analysis]
---

# Voice Cloning & Deepfake Attacks (Defense/Lab-Demo Skill)

## When to Use
- Demonstrating to a team what voice-cloning and deepfake attacks look like, using **your own recorded voice only**, so they can design and validate detection/verification controls.
- Benchmarking deepfake-audio detectors (false positive/negative rates) against fresh synthetic samples.
- Red-team style lab test of a liveness system (voice auth, video KYC) **with written authorization** — you control both the demo target and the samples.

## Lab Setup & Sample Collection (own voice only)
1. Record 30–120 s of clean your-own-voice samples: 44.1 kHz WAV, quiet room, single speaker, varied intonation. More/longer samples → better cloning fidelity. Also record a held-out 10 s clip the model never sees (for detection experiments).
2. Install pipeline: Coqui XTTS v2 (fast, zero-shot 6 s reference), Tortoise TTS (higher fidelity, slow), RVC (voice conversion on real audio, best timbre match). *Check: each model produces a WAV from a reference clip.*
3. Build `demo_dataset/` with pairs: `real_XX.wav` vs `fake_XX.wav` (same sentence, same mic). Keep a manifest CSV with model, version, seed, duration. *Done = manifest with ≥10 real/fake pairs.*
4. Ethics-free framing: every file traces to your own recordings; never target a real person's voice, even for demo.

## Procedure: Cloning Demo Pipeline
1. XTTS zero-shot: 6 s reference → full sentence synthesis. Compare waveform + listening test against source. *Check: output plays and matches phrasing.*
2. Tortoise/RVC for high-fidelity variant; note inference time and artifacts per model. *Check: side-by-side A/B log with perceived quality notes.*
3. Telephony delivery: resample fake audio to 8 kHz, encode G.711 µ-law (or run through a softphone recorder), then decode. Save the "telephony" version. *Check: artifacts survive round-trip but spectral detail is lost.*
4. Video deepfake demo: generate an avatar lip-synced to the fake audio (open-source talking-head tools), record liveness prompts your system uses. *Check: audio/visual sync offset measurable (<200 ms typical pass threshold).*

## Procedure: Detection & Defense Evaluation
1. Spectral inspection: plot spectrograms (librosa/matplotlib) of real vs fake. Look for missing formant detail, over-smoothed high band, phase incoherence, unnatural prosody pauses. *Check: annotated spectrogram pairs in report.*
2. Classifier detection: run open detectors — ASVspoof-trained models, AASIST, speech-brain/ RawNet2, plus commercial APIs — over the whole demo dataset. Record per-model score per file. *Check: CSV of scores; flag threshold chosen.*
3. Compute metrics: TPR at fixed FPR=1% and 5%, equal error rate (EER), and cross-condition degradation (studio WAV vs telephony codec). *Check: table with EER per model per condition.*
4. Watermarking test: if the pipeline (or a vendor) supports audio watermarking, embed, then compress to 8 kHz µ-law and re-check extraction. *Check: watermark survives or fails — document which.*
5. Liveness weakness testing (authorized target only): replay attack (recorded legitimate voice through speaker/phone), synthetic voice through telephony path, avatar video + synced audio for video liveness. Log which challenge types catch which sample. *Check: liveness matrix (attack type × pass/fail).*

## Pitfalls
- M4A/OGG/mic AGC samples degrade cloning; convert to mono WAV first and disable processing.
- Detectors trained on studio audio collapse on 8 kHz codec audio — always test the telephony condition separately, it is where false negatives live.
- False positives are the real deployment problem: legitimate speakers with unusual prosody/noisy mics get rejected. Measure FPR on ≥100 real clips, not 10.
- Low sample rate "enhancement" (upscaling 8 kHz→48 kHz) before detection can both help and hurt; test both orders.
- Avoid legally sensitive content: no celebrity/public-figure voice, no active system without authorization.

## Verification (MANDATORY)
1. Fresh reproduce: rerun the full pipeline on a new recording session; dataset and scores must regenerate from scripts alone (`make demo`).
2. Negative control: run detectors on the held-out **real** clips — scores must classify as real; a detector flagging real audio defines its FPR, report it.
3. 60 s artifact check: every synthetic artifact plays end-to-end, is ≤60 s of generated audio, and the manifest lists model/seed/version — no orphan files.
4. Tag each finding `CONFIRMED` (quantified: EER/FPR numbers, raw scores quoted) or `REJECTED` (e.g., detector caught all samples at 0% FPR). Delete all generated audio files after the report is signed off; keep only the manifest and spectrograms.

## Handoff
- Detection gaps and prompt/synthesis abuse chains → `llm-app-pentest` (voice-driven agents, TTS-enabled LLM apps).
- Sample/audio artifacts worth retention rules → `malware-analysis` (artifact handling discipline).
- Findings needing disclosure to a vendor or org → `bug-bounty-reporting` for report structure.
