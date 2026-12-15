#!/usr/bin/env bash
# subdomain_enum.sh - passive subdomain enumeration
# Sources: crt.sh JSON, certspotter API, web.archive.org (wayback CDX).
# Dedupes, then verifies live DNS via getent.
#
# Usage: ./subdomain_enum.sh <domain> [output_file]
#   output_file default: ./subdomains_<domain>.txt
#
# Done criterion: output file exists and contains at least one live
# (DNS-resolving) subdomain; live results are also printed to stdout.

set -u

if [ $# -lt 1 ]; then
    echo "Usage: $0 <domain> [output_file]" >&2
    exit 1
fi

DOMAIN="$1"
OUT="${2:-subdomains_${DOMAIN}.txt}"
RAW=$(mktemp)
LIVE=$(mktemp)
trap 'rm -f "$RAW" "$LIVE"' EXIT

UA="Mozilla/5.0 (compatible; subdomain_enum/1.0)"

# --- crt.sh -------------------------------------------------------------
crtsh() {
    curl -s --max-time 60 -A "$UA" \
        "https://crt.sh/?q=%25.${DOMAIN}&output=json" \
        | jq -r 'try (.[].name_value | split("\n")[])' 2>/dev/null
}

# --- certspotter --------------------------------------------------------
certspotter() {
    curl -s --max-time 60 -A "$UA" \
        "https://api.certspotter.com/v1/issuances?domain=${DOMAIN}&include_subdomains=true&expand=dns_names" \
        | jq -r 'try (.[].dns_names[])' 2>/dev/null
}

# --- wayback (CDX) ------------------------------------------------------
wayback() {
    curl -s --max-time 60 -A "$UA" \
        "https://web.archive.org/cdx/search/cdx?url=*.${DOMAIN}&output=text&fl=original&collapse=urlkey&limit=10000" \
        | awk -F/ '{print $3}' 2>/dev/null
}

{
    crtsh
    certspotter
    wayback
} > "$RAW"

# Clean, strip wildcards, dedupe, drop the apex itself and out-of-scope
grep -E "^([a-zA-Z0-9_-]+\.)+${DOMAIN//./\\.}$" "$RAW" \
    | sed 's/^\*\.//' \
    | grep -viE "\.(php|html|js|css|png|jpg|jpeg|gif|svg|pdf|xml|json)$" \
    | sort -u -o "$OUT"

echo "[*] Collected $(wc -l < "$OUT") unique subdomains for ${DOMAIN} -> ${OUT}"

# --- Live DNS check -----------------------------------------------------
while IFS= read -r host; do
    if getent hosts "$host" > /dev/null 2>&1; then
        ip=$(getent hosts "$host" | head -1 | awk '{print $1}')
        echo "${host} [LIVE] ${ip}"
    fi
done < "$OUT" | tee "${OUT%.txt}_live.txt"

LIVE_COUNT=$(grep -c '\[LIVE\]' "${OUT%.txt}_live.txt" 2>/dev/null || true)
echo "[*] ${LIVE_COUNT} live (DNS-resolving) subdomains -> ${OUT%.txt}_live.txt"

if [ "${LIVE_COUNT:-0}" -gt 0 ]; then
    echo "[+] Done: output file written with live subdomains."
    exit 0
else
    echo "[!] Done, but no live subdomains found (still wrote candidate list)."
    exit 0
fi
