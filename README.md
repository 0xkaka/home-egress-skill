# home-egress-skill

**Verify residential exit IPs with evidence, track cross-session drift, audit OpenVPN configs, and export private URnetwork / VPN Gate routes — built for AI agents and humans.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-brightgreen.svg)](pyproject.toml)
[![Tests](https://github.com/0xkaka/home-egress-skill/actions/workflows/tests.yml/badge.svg)](https://github.com/0xkaka/home-egress-skill/actions/workflows/tests.yml)

**English** · [简体中文](README.zh-CN.md) · [Quick start](#quick-start) · [Commands](#commands) · [What's new in v2.2](#whats-new-in-v22) · [Security boundaries](#security-boundaries)

---

## Overview

`home-egress-skill` packages a portable `SKILL.md` agent skill and a zero-dependency Python 3.9+ CLI ([`skills/home-egress/scripts/egress.py`](skills/home-egress/scripts/egress.py)) for working with home broadband egress proxies:

- **Evidence-based exit checks (`check-ip`)**: Runs 3 full `curl` probes (no ambient proxy leakage, no argv credential exposure), queries `api.ipquery.io` over HTTPS plus local reverse DNS, outputs latency stats (`min`/`avg`/`max`) and a boolean `assessment.checks` breakdown, and enforces `--strict` (exit `3` on unmet checks).
- **Cross-session drift ledger (`ledger`)**: Summarizes private `0600` JSONL audit ledgers written by `check-ip --ledger` — tracking pass rate, unique IPs, countries, per-label rollups, and IP drift transitions (`--fail-on-drift`).
- **Whitelist OpenVPN auditor (`ovpn-audit`)**: Scans untrusted `.ovpn` files (or Base64 VPN Gate blobs) for dangerous execution/credential directives, blocks unsupported syntax, and writes re-verified `0600` filtered copies.
- **URnetwork Operator API client (`urnetwork`)**: Anonymous location supply lookup, offline `--dry-run` previews, stdin auth-code login, hosted proxy management, in-memory verification (`--urnetwork-client-id`), and private `0600` exports for **Clash/Mihomo**, **sing-box**, **Shadowrocket**, **curl**, and standard **proxy URI**.
- **VPN Gate mode advisor (`vpngate decide`)**: Deterministic 4-mode deployment triage for [`vpngate-auto-sub`](https://github.com/erick-hj010/vpngate-auto-sub) based strictly on confirmed user assets.

## Quick start

### Option 1: Install as an Agent Skill

Install into Antigravity, Claude Code, Codex, Cursor, Hermes, Grok, OpenClaw, or `~/.agents/skills`:

```bash
npx skills add 0xkaka/home-egress-skill
```

Or use the zero-Node conflict-safe shell installer:

```bash
git clone https://github.com/0xkaka/home-egress-skill.git
cd home-egress-skill
./install.sh --target antigravity --dry-run --backup
./install.sh --target antigravity --backup
```

Supported `--target` values: `agents,claude,codex,hermes,grok,antigravity,cursor,openclaw` (also supports `--copy` and `--uninstall`).

### Option 2: Install CLI directly (`pipx` / `uv`) or run from source

```bash
# Install `home-egress` command (zero runtime dependencies)
pipx install git+https://github.com/0xkaka/home-egress-skill.git
# or: uv tool install git+https://github.com/0xkaka/home-egress-skill.git

# Or run directly without installation (Python 3.9+ stdlib only; live probes need curl)
CLI=skills/home-egress/scripts/egress.py
python3 "$CLI" doctor
python3 "$CLI" urnetwork create --country JP --dry-run --json
python3 "$CLI" vpngate decide --has-vps --json
```

## Commands

| Command | Purpose |
| --- | --- |
| `doctor` | Check Python, `curl`, `git`, `npx`, `mihomo >= 1.19.34`, `sing-box`, `openvpn`, URnetwork auth state, and installed skills. |
| `check-ip` | Run 3-probe stability + latency checks, HTTPS IPQuery + PTR lookup, strict country/IP matching, and optional `0600` JSONL ledger logging. |
| `ledger` | Summarize a private `0600` JSONL audit ledger (pass rate, unique IPs, countries, per-label rollups, drift events, `--fail-on-drift`). |
| `ovpn-audit` | Whitelist-audit `.ovpn` configs (supports `- --base64`) and optionally write a re-audited `0600` copy via `--sanitize-out`. |
| `urnetwork ...` | `login`, `locations`, `providers`, `create`, `hunt` (auto-screen up to 5 pinned providers), `list`, `remove`, `rotate`, and `export` (`clash` / `sing-box` / `shadowrocket` / `v2rayn` / `curl` / `uri`, with optional dual-DoH `--resolve-ip --with-loop-guard`). |
| `vpngate decide` | Recommend one of 4 `vpngate-auto-sub` deployment modes from confirmed assets (`--overseas`, `--has-vps`, `--has-airport`, `--has-cloudflare`). |

<details>
<summary>Common CLI recipes</summary>

```bash
CLI="python3 skills/home-egress/scripts/egress.py"

# 1. Verify a local Clash/Mihomo/sing-box proxy listener against Japan in strict mode
$CLI check-ip --proxy http://127.0.0.1:7890 --expect-country JP --strict --json

# 2. Record periodic checks to a private 0600 ledger and check for cross-session IP drift
$CLI check-ip --proxy http://127.0.0.1:7890 --label jp-main --ledger "$HOME/egress-audit.jsonl" --strict --json
$CLI ledger "$HOME/egress-audit.jsonl" --label jp-main --fail-on-drift --json

# 3. Check live URnetwork supply anonymously, then login privately via stdin
$CLI urnetwork locations --query "Singapore" --type country --json
printf '%s' "<AUTH_CODE>" | $CLI urnetwork login --code-stdin --save --json
$CLI urnetwork list --json

# 4. Auto-hunt a clean pinned US residential exit (max 5 tries) and export to sing-box with DoH anti-loop guard
$CLI urnetwork hunt --country US --max-tries 5 --export-format sing-box --resolve-ip --with-loop-guard --out "$HOME/ur-singbox.json" --json

# 5. Check a hosted URnetwork proxy in memory (with connectivity + speed verification) and export
$CLI check-ip --urnetwork-client-id "$PROXY_ID" --expect-country US --verify-connectivity --strict --json
$CLI urnetwork export --client-id "$PROXY_ID" --format v2rayn --protocol https --out "$HOME/ur-v2rayn.txt"
$CLI urnetwork export --client-id "$PROXY_ID" --format clash --protocol https --out "$HOME/ur-clash.yaml"
$CLI urnetwork export --client-id "$PROXY_ID" --format uri --protocol https --out "$HOME/ur-proxy.uri"

# 6. Audit a downloaded OpenVPN profile before running it
$CLI ovpn-audit candidate.ovpn --sanitize-out "$HOME/filtered.ovpn" --json
```

</details>

## What's new in v2.2

1. **Automated pinned residential hunter (`urnetwork hunt`)**: Speed-ranks providers for a country/location (`--country US` or `--location-id`), pins one provider at a time (up to `--max-tries 5`), waits 3s to settle, runs 3-probe stability + HTTPS IPQuery clean-flag verification + live `generate_204`/`x.com`/throughput checks, automatically cleans up **only failed temporary proxies created in that run** (never touching pre-existing slots), stops immediately on quota/plan errors, and optionally writes the winning export to a private `0600` file.
2. **Real connectivity & speed checks (`check-ip --verify-connectivity`)**: Tests `https://www.google.com/generate_204`, `https://x.com/`, and a 256 KiB throughput download through the proxy via isolated `curl` stdin config, adding `connectivity_ok` to `assessment.checks`.
3. **Dual-DoH gateway IP resolution & `sing-box` TUN loop guard (`--resolve-ip --with-loop-guard`)**: Cross-checks `dns.google` and `cloudflare-dns.com` to resolve the real gateway IPv4 while rejecting local `198.18.0.0/15` Fake-IPs, preserves original `tls.server_name` for HTTPS proxies, and emits `tun_route_exclude_address` + direct IP CIDR rules.
4. **Plaintext V2rayN export (`--format v2rayn`)**: Emits clean unencoded plaintext URIs (`https://` / `http://` / `socks://...#tag`) to avoid V2rayN Base64 import garbling.

## What's new in v2.1

Building on upstream `residential-egress-skill` v2.0.0, this release adds:

1. **`sing-box` & `uri` exports**: Export URnetwork hosted proxies directly as sing-box JSON outbounds (with TLS SNI & certificate validation for HTTPS) or standard percent-encoded proxy URIs (`https://`, `http://`, `socks5h://`) for `ALL_PROXY` / Playwright / HTTP clients.
2. **Audit ledger drift analysis (`ledger`)**: Inspect private `0600` JSONL ledgers from `check-ip --ledger` to report pass rate, unique exit IPs, per-label rollups, and IP drift transitions — with `--fail-on-drift` returning exit code `3` for automated monitoring.
3. **Structured gate breakdown & latency stats**: `check-ip --json` now outputs `latency_summary` (`min_ms`, `avg_ms`, `max_ms`) and `assessment.checks` (boolean map of every strict gate) so AI agents don't need to parse prose to see what failed.
4. **Broader residential PTR & datacenter coverage**: Added broadband PTR patterns across Hong Kong, Singapore, Taiwan, South Korea, Australia/New Zealand, Europe, and North America, plus additional VPS/cloud datacenter signatures.
5. **`pyproject.toml` packaging & `sing-box` diagnostics**: Installable via `pipx` / `uv tool install` as `home-egress`, while keeping zero third-party runtime dependencies and full compatibility with `npx skills add`.

## Testing

```bash
REQUIRE_LOOPBACK_TESTS=1 python3 -m unittest discover -s tests -v
```

All tests use Python's built-in `unittest` with synthetic fixtures, isolated temporary directories, and two local loopback mock servers (automated in GitHub Actions across Python 3.9, 3.12, and 3.14).

## Security boundaries

- `check-ip` evaluates local evidence only (`RESIDENTIAL_CANDIDATE` is a heuristic, not a guarantee of household ownership, fraud score, or future uptime).
- Hosted URnetwork proxies and optional MCP `fetch` ([`.mcp.json`](.mcp.json)) terminate on URnetwork's servers; volunteer relays are untrusted third parties. Always connect to `https://` targets and never route banking, payment, or primary password traffic over public residential relays.
- Credentials, exported configs, and audit ledgers use `0600` private files with symlink/hardlink refusal. See [SECURITY.md](SECURITY.md) for full details.

## Related Web Companion Tools

- **[VPSding IP Lab (`vpsding.com/ip/`)](https://vpsding.com/ip/)**: Free browser-based 32-source IP reputation & Claude 20-domain split-routing checker (fuses AbuseIPDB + 9 live DNSBLs + Scamalytics + ProxyCheck.io + IP-API + IPQuery.io + Shodan InternetDB + `/24` subnet neighbor pollution + BGP/RDAP/WebRTC).
- **[HomePort (`0xkaka/homeport`)](https://github.com/0xkaka/homeport)**: One-click residential chained-proxy configuration generator for Clash / Mihomo / Shadowrocket / Surge / Loon / sing-box ([Web Generator](https://0xkaka.github.io/homeport/)).

## Credits & License

- Licensed under the [MIT License](LICENSE).
- Forked and extended from [`Aviatorxx/residential-egress-skill`](https://github.com/Aviatorxx/residential-egress-skill) (MIT, Copyright (c) 2026 Aviatorxx).
- Upstream ecosystems: [URnetwork](https://ur.io) · [`vpngate-auto-sub`](https://github.com/erick-hj010/vpngate-auto-sub) · [VPN Gate](https://www.vpngate.net/)
