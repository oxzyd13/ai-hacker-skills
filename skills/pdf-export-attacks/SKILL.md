---
name: pdf-export-attacks
description: "PDF/image/office export attacks: SSRF, HTML injection, local file read, RCE"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, pdf, ssrf, export]
    related_skills: [ssrf-cloud-deepdive, web-exploitation, rce-anything, bug-bounty-reporting]
---

# PDF Export Attacks

Adaptive playbook for document-conversion features: PDF/image/office export pipelines (WeasyPrint, wkhtmltopdf, Puppeteer/Chrome headless, LibreOffice, ImageMagick, PDF generators) as SSRF, local-file-read, XSS-in-PDF, and RCE vectors. These features exist in nearly every SaaS and are rarely in scope of generic web testing.

## When to Use
- Any "export to PDF/print/download report/invoice", URL-to-PDF converters, image resize/upload-processing endpoints, office-file import/convert, or server-side rendering of user HTML.

## Procedure

1. **Fingerprint the converter.** Trigger a real export and read the output: PDF metadata (`pdfinfo`, Producer/Creator field → wkhtmltopdf/WeasyPrint/Puppeteer/iText), response headers, error pages on malformed input, and rendering behavior (WeasyPrint ignores JS; Puppeteer executes it). Image processors: EXIF/tool errors reveal ImageMagick/GraphicsMagick/pillow.
   *Check:* converter engine + version named in notes; each subsequent vector chosen accordingly.

2. **URL/resource loading → SSRF.** Anywhere the feature takes a URL or HTML: `<iframe src>`, `<img src>`, `<link rel=stylesheet>`, CSS `@import`/`background: url()`, `<object>/<embed>`, and `<base href>` — point each at your OOB listener (unique subdomain per tag type for attribution). Internal proof: load `http://169.254.169.254/latest/meta-data/` (chain `skills/ssrf-cloud-deepdive`), `http://localhost:PORT` (sweep common internal ports), and internal hostnames found in DNS.
   *Check:* OOB callback logged AND/OR internal content visible in the rendered PDF — quote the rendered bytes (text extraction shows the metadata/creds).

3. **Local file read.** `file://` URIs in the same tags: `<iframe src="file:///etc/passwd">`, CSS `@import url(file:///etc/passwd)`, WeasyPrint `url('file:///...')` in stylesheets, and PDF/XSL features that reference local paths. Compare which scheme filters exist (`file:` blocked? try `file:///` vs `file:` vs local hostnames). Exfil larger files via CSS: load the file as a stylesheet and use a font/src URL that hits your listener with the content, or render into the PDF and extract text.
   *Check:* `/etc/passwd` (or better: app config with creds) content quoted in the rendered output or exfil callback.

4. **HTML/JS injection into the document.** Headless-Chrome converters execute JS: same-origin fetch of `/api/*` with the user's cookies (the PDF renders with the victim's session → read other users' data into the export), page XSS payloads that run server-side, and CSS-based content exfil. For office converters: formula injection (=cmd) in CSV/XLSX exports opens in Excel client-side, and macro/document payloads for LibreOffice import paths.
   *Check:* rendered PDF contains data from an authenticated endpoint the exporting user shouldn't see, or the JS executed (OOB from within the converter).

5. **Processing-layer RCE.** ImageMagick policy weaknesses (CVE-2016-3718+ family: MVG/MSL/SVG delegates), SVG-with-external-entities (XXE in SVG parsing → file read), PDF library CVEs per fingerprint, LibreOffice macro execution on import if enabled, and upload+convert chains where the intermediate file path is controllable (path traversal in filename → write converted output to a web-root, chain `skills/rce-anything`).
   *Check:* code-exec evidence (OOB callback or command output in rendered doc) — a parser error alone is REJECTED.

6. **Chain and report.** Best impact chain usually: SSRF/file-read → cloud creds or internal API tokens → data access. Document the exact input (HTML/SVG/file), the converter that processed it, and the rendered/exfiltrated proof. Then `skills/bug-bounty-reporting`.
   *Check:* one end-to-end reproducible chain saved with all raw artifacts.

## Pitfalls
- `file://` may work for `/etc/passwd` but fail for app files due to chroot/container mount namespaces — enumerate what the converter process can actually see (its own `/proc/self/environ` via file-read is a good map).
- WeasyPrint ignores JavaScript entirely — JS-based payloads prove nothing there; use CSS/url primitives. Conversely Puppeteer-based converters may CSP-block inline JS — test each engine's real behavior.
- The PDF renders asynchronously: OOB fires on conversion, not on your HTTP request — wait for the render completion signal before concluding "no callback".
- Text extraction (pdftotext) may mangle internal content — use `--raw`, try image rendering of the page, and diff the PDF bytes for hidden objects.
- Large-file exfil via rendered output truncates at page size — chunk via CSS URLs (one request per line) for big secrets.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: re-submit the payload document/HTML and re-extract the proof from the new output — tool-UI summaries don't count.
2. Negative control: a payload with inert content (no URL/file reference) must NOT produce the callback or the internal content — proves the check detects real resource loading.
3. Artifact check: re-run after 60s — conversion queues and cached renders fake success; the callback timestamp and the new PDF's content must both be fresh. Re-login if the export needs auth.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Internal service discovered → `skills/api-hacking` or `skills/ssrf-cloud-deepdive` for the deeper chain.
- Creds/tokens in rendered config → `skills/password-attacks` / `skills/cloud-sec`.
- Converter RCE → `skills/rce-anything` then `skills/infra-pentest`.
- Report → `skills/bug-bounty-reporting`.
