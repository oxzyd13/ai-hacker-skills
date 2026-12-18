---
name: captcha-bypass
description: "Captcha bypass: reCAPTCHA, hCaptcha, Turnstile, Arkose, image OCR"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [captcha, recaptcha, hcaptcha, turnstile, arkose, bypass, waf]
    related_skills: [rate-limit-bypass, waf-evasion-methodology, auth-bypass, llm-app-pentest]
---

# Captcha Bypass

Captcha-protected endpoints (register, login, password reset, checkout, comment) block automated testing. This playbook enumerates the failure modes captchas actually have and picks the bypass from what the implementation leaks — per type: image captcha, reCAPTCHA v2/v3/Enterprise, hCaptcha, Cloudflare Turnstile, Arkose/FunCaptcha, and OTP-as-captcha.

## When to Use
- An automated flow is gated by a captcha: registration, login after failures, password reset, payment, scraping, or form submission.
- Rate-limit tests get blocked at step 1 because the form demands a captcha token.

## Procedure

1. **Fingerprint the captcha.** From the page: script origins (google.com/recaptcha, hcaptcha.com, challenges.cloudflare.com, funcaptcha.com/arkoselabs), widget rendering, and which API call the front-end makes to verify. Note where the token lands (form field `g-recaptcha-response` / `h-captcha-response` / `cf-turnstile-response` / arkose `token`) and whether the BACKEND validates it at all.
   *Check:* captcha type + verification endpoint named in notes.

2. **Server-side validation gaps — test FIRST, cheapest win.** Remove the captcha field/token entirely and submit. Replay an already-used token (most backends don't check `remoteip` or one-time-use). Submit an empty token. Send a known-static test key response (`03AGdBq2...` reCAPTCHA test keys, `10000000-aaaa-bbbb-cccc-000000000001` hCaptcha universal test token). If the backend only checks field presence, any string passes.
   *Check:* POST without/with-stale/with-fake token succeeds where it should fail — quote the response pair.

3. **Client-side-only enforcement.** If the token check happens in JS before submit (never hits the server), intercept the request (Burp, `python3 tools/account_pool.py export` style flows) and submit without solving. Front-end gate = no gate.
   *Check:* server accepted a request the browser UI would have blocked.

4. **Image captcha → OCR + attack surface.** Legacy image captchas: check for a hardcoded/uniform answer (same string every load), session-embedded answer, or answer leak in HTML/JS comment. OCR route: fetch image, preprocess (threshold/upscale), Tesseract (`tesseract img.png out --psm 7`), retry on low-confidence — measure solve rate, it only needs to beat the attempt window. Also check audio alternative endpoint (`/audio` variants of legacy captcha) — speech-to-text via whisper.cpp is higher-accuracy than image OCR.
   *Check:* measured solve rate over ≥10 samples with raw outputs; token accepted server-side.

5. **reCAPTCHA v3 / score-based.** v3 returns a score without user interaction: low scores usually only degrade UX, not block — test whether score 0.1 still processes. `action` mismatch (front-end `action:login` vs backend checking any action) and site-key reuse across environments (dev/test keys valid on prod) are common. For Enterprise, check assessment tolerance.
   *Check:* a replayed/low-score/minimal token passes server-side validation — quote the API response body (`{"success":true,"score":...}`).

6. **Arkose/Turnstile/hCaptcha robust families.** These validate server-side via their API — direct forgery rarely works. Viable angles: replay across requests until the one-time-use is enforced (measure the window), token minting via the widget's own flow when headless (Playwright + real browser context — the challenge trusts the browser fingerprint), and third-party solving services as an operational fallback (2captcha/anticaptcha API — cost per solve is the tradeoff, document it). For OTP-as-captcha: chain `skills/mfa-bypass-advanced`.
   *Check:* one reproducible bypass or an automated-solve pipeline with measured cost/solve-rate; a bare "captcha is hard" is REJECTED.

## Pitfalls
- Token accepted ≠ bypass proven: some backends log score-failures and flag accounts — verify the ACTION completed (account created, email sent), not just a 200.
- reCAPTCHA tokens are short-lived (~2 min) and single-use per action — a replay success that only worked once may be a race, re-run after 60s.
- Solving services return garbage tokens on modern Arkose (rotation + fingerprint checks) — measure success rate before depending on them.
- OCR on image captcha fails silently on noise-injection types; the solve-rate measurement is the evidence, not one lucky read.
- Cloudflare Turnstile tokens bind to the site key + context — minting from a DIFFERENT site key sometimes passes when the backend only checks `success:true` without `sitekey` match.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: replay the winning bypass and quote the server's action-completion output — tool-UI summaries don't count.
2. Negative control: submit with a token that is provably invalid (truncated/rotated) — must be rejected; proves the check detects real validation weakness.
3. Artifact check: re-run after 60s and after a fresh page load — token TTLs and one-time-use enforcement fake success.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Captcha gates rate-limit testing → `skills/rate-limit-bypass` (the captcha was the limiter).
- Captcha on login/register → `skills/auth-bypass` for the flow around it.
- OTP/MFA as challenge → `skills/mfa-bypass-advanced`.
- Report → `skills/bug-bounty-reporting`.
