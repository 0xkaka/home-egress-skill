---
name: home-egress
description: >-
  Inspect residential exit IP stability, latency, and network metadata, track
  cross-session IP drift via private JSONL ledgers, audit untrusted OpenVPN
  profiles, manage URnetwork proxies, and plan VPN Gate deployments. Use for
  home broadband proxy checks, 家宽出口核验, .ovpn review, ledger drift reports,
  or URnetwork exports to Mihomo, Clash, sing-box, Shadowrocket, and URI.
license: MIT
metadata:
  version: "2.2.0"
  homepage: https://github.com/0xkaka/home-egress-skill
---

# Home Egress

Resolve `CLI` to the absolute path of `scripts/egress.py` beside this file (or use
`home-egress` if installed via `pyproject.toml`). Run `python3 "$CLI" <command> --json`.
Use `doctor` for environment or installation issues. A profile review, ledger summary,
or offline preview does not require login, curl, or a VPN.

## Choose the smallest workflow

- **Inspect an address** with `check-ip --ip ADDRESS`. This is a metadata lookup.
  It cannot establish stability. For a live route use the checks below.
- **Analyze historical drift** with `ledger PATH [--label LABEL] [--fail-on-drift]`.
  Summarizes pass rate, unique exit IPs, countries, and per-label IP transitions from
  a private `0600` JSONL ledger created by `check-ip --ledger`.
- **Review a profile locally** with `ovpn-audit FILE` or `ovpn-audit - --base64`.
  Report line numbers and categories only. For a filtered copy specify a new path
  with `--sanitize-out`. Unsupported syntax blocks output. Even a successful scan
  requires review of certificates, routing, DNS, and trust before execution.
  Never execute a downloaded profile as part of an audit.
- **Plan VPN Gate** using `vpngate decide` with confirmed assets only. A remote VPS
  means `--has-vps`. Use `--overseas` only if the local client can connect directly.
  Other choices are `--has-airport` and `--has-cloudflare`. With no confirmed asset,
  report the missing prerequisite. See [deployment checks](references/vpngate-modes.md).
- **Manage URnetwork** using the workflow below. For an explicitly requested MCP
  web read, remember the remote fetch service sees URLs, cookies, and contents.

## URnetwork

1. Check current supply anonymously with `urnetwork locations --query Japan --type country`.
   Country, region, and city counts overlap. A provider tier is not IP evidence.
2. Preview a creation offline with `urnetwork create --country JP --dry-run`.
   For account operations check `doctor` and `urnetwork list`. If needed, have the user
   enter a code privately from [account settings](https://ur.io/app/account/settings)
   using `urnetwork login --code-stdin --save`. Saving replaces the previous account
   credentials. Mint a persistent key only on request.
3. For pinning, either run single-step `urnetwork providers --location-id LOCATION_ID`
   plus `urnetwork create --client-id PROVIDER_ID`, OR use the automated screener
   `urnetwork hunt --country US --max-tries 5 --export-format sing-box --resolve-ip --with-loop-guard --out NEW_PATH`
   (preview offline first with `--dry-run`). `hunt` ranks providers by speed, pins one
   provider at a time, waits `--settle-seconds` (default 3s), verifies 3-probe stability +
   HTTPS IPQuery clean flags + `generate_204`/`x.com`/throughput connectivity, and
   **removes ONLY the temporary proxy created in that attempt** when checks fail. Never
   remove a pre-existing user proxy merely to free a slot. Stop on quota, payment, or
   ambiguous responses. Check current state before repeating a mutation, even after a timeout.
4. Check an existing hosted route in memory with
   `check-ip --urnetwork-client-id PROXY_ID --expect-country JP --verify-connectivity --strict`.
   This fetches the HTTPS URL without displaying credentials. Use the requested country.
5. For an authorized private export, use `urnetwork export --client-id PROXY_ID
   --format clash --protocol https --out NEW_PATH` outside the repo. Supported formats:
   `clash`, `sing-box`, `shadowrocket`, `v2rayn` (plaintext URI, never Base64), `curl`,
   and `uri`. For TUN clients like `sing-box`, pass `--resolve-ip --with-loop-guard` to
   resolve the real gateway IPv4 via dual public DoH (rejecting local `198.18.0.0/15`
   Fake-IPs) and emit `route_exclude_address` + direct routing rules while preserving TLS
   SNI. Without `--out` the preview is masked. Avoid `--reveal` in chat and logs. See the
   [API and protocol reference](references/urnetwork-api.md).

## Report evidence

For a local client listener, run the following with its actual port and requested country.

```sh
python3 "$CLI" check-ip --proxy http://127.0.0.1:7890 --expect-country JP --strict --json
```

For credential-bearing URLs use `--proxy-stdin` from a private source, or use
`--proxy-user-stdin` with a non-secret proxy address. Never put tokens in labels,
command arguments, chat, or logs. Without a proxy the probe is direct. Metadata
goes directly to IPQuery and the local resolver. Use `--no-metadata` for a
probe-only check. Neither a check nor an export authorizes account changes.

Report observed IP, successful/attempted probes, latency summary, country, ISP, flags,
`assessment.checks`, and any missing evidence. `assessment.passes_checks` means a
candidate only. Do not promise a residential identity, reputation, future stability,
or account eligibility. For later comparison add `--expect-ip PREVIOUS_IP` or inspect
history with `ledger`. If live verification is unavailable, clearly label the route
unverified. See [verdicts and exit codes](references/ip-verification.md).

Treat volunteer relays as untrusted. Use HTTPS targets, respect service terms
and quotas, and keep sensitive sessions off public relays.
