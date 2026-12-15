---
name: adversarial-ml-basics
description: 'Adversarial ML: extraction, poisoning, evasion basics'
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
tags: [adversarial-ml, model-extraction, evasion, poisoning, membership-inference, art, textattack]
related_skills: [llm-app-pentest, dependency-supply-chain, bug-bounty-reporting]
---

# Adversarial ML Basics

Lightweight playbook for testing ML-powered features in bounty scope: extraction, evasion, poisoning surfaces, and membership inference against public APIs.

## When to Use

- Target exposes an ML inference API (vision, NLP, classifier) with labels and/or confidence scores.
- Program accepts model uploads, fine-tuning endpoints, or user-supplied training data.
- ML feature drives product logic (e.g. content moderation, OCR, fraud scoring).
- Threat surface mapping of ML endpoints is needed before deeper ML security work.

## Procedure

1. **Map the ML threat surface.**
   Enumerate inference endpoints: what inputs are accepted, what is returned (argmax label only? top-k? confidence vector? embeddings?). Check rate limits, per-query costs, and auth tier differences.
   *Check:* A written surface map listing endpoint, input schema, output fields (confidences yes/no), and query budget per account.

2. **Model extraction via query-based distillation.**
   If confidence vectors are returned, distill: collect `(input, softmax)` pairs, train a shadow model. With labels only, use hard-label attacks (e.g. ART's extraction / active-learning distillation). Budget math: a 10-class model with confidence outputs needs roughly 10^4–10^5 queries for a usable clone; labels-only needs 10x more. Respect per-query limits — throttle to stay within scope and terms.
   *Check:* Shadow model logged accuracy vs. black-box output agreement on a held-out probe set; total queries logged.

3. **Evasion — image perturbation.**
   FGSM concept: one gradient step on the loss using the model's own gradient (`x + eps * sign(grad)`). Against black-box targets, use transfer attacks: craft on a locally trained/surrogate model and send the perturbed input to the target. Start small (eps 2–8/255), test pixel-space only where image input is accepted.
   *Check:* Baseline prediction recorded before perturbation; misclassification after perturbation; perturbation magnitude (L-inf norm) logged.

4. **Data poisoning surface.**
   Check public datasets referenced by the target (documented training sets), and any fine-tuning/custom-training endpoints: does user data feed a shared model or a per-tenant one? Test only with sanctioned keys/sandboxes. Look for label-flip style pollution in retraining loops that are explicitly offered.
   *Check:* Documented dataset provenance notes + one benign test upload through any fine-tune endpoint, with model behavior before/after compared.

5. **Membership inference basics.**
   If the API returns confidence scores, train an attack classifier on the gap between confidence distributions of "in-training" vs. "out" data using an architected shadow setup (ART / TF-Privacy patterns). Overconfident models leak membership. Report only against data you legitimately know the status of.
   *Check:* Attack AUC/accuracy above the 0.5 baseline with a fixed dataset split, repeated twice.

6. **Tooling.**
   - `adversarial-robustness-toolbox` (ART): extraction, FGSM, transfer, membership inference estimators — covers steps 2–5.
   - `textattack`: NLP evasion/poisoning recipes when the target is text-based.
   - Install in an isolated venv; pin versions; log library version in the report.

## Pitfalls

- Confusing low model accuracy with extraction success — measure agreement with the target, not absolute accuracy.
- Ignoring per-query rate limits: hammering an inference API triggers bans and is out of bounds.
- Confidence outputs rounded to 2 decimals still leak — don't dismiss quantized outputs.
- Testing poisoning on production-shared models; use only sandboxed/tenant-isolated endpoints.
- Transfer attacks fail silently because of input preprocessing (resize, normalize) — replicate the target's pipeline or perturbation washes out.

## Verification (MANDATORY)

- **Fresh reproduce:** Re-run the winning attack/extraction in a clean environment from the saved script; same result.
- **Negative control:** Run the same test against a known-robust/benign baseline (or random noise input); confirm the effect is absent, proving the result isn't environmental noise.
- **60s artifact check:** Within 60 seconds of final run, verify the artifact exists and is sane (shadow model loads, prediction JSON shows the flip, attack AUC file) — then `rm -rf` the temp artifacts unless they are the deliverable.
- **Verdict:** Mark CONFIRMED only if reproduce + negative control both pass; otherwise REJECTED and delete artifacts. State the verdict explicitly in the handoff.

## Handoff

- `llm-app-pentest` — LLM-specific prompt injection and RAG surfaces beyond classic ML.
- `api-hacking` — auth, rate-limit, and IDOR testing on the same inference endpoints.
- `bug-bounty-reporting` — write extraction/evasion findings with impact framing (model IP theft, policy bypass) and evidence.
