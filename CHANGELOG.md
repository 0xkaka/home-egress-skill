# Changelog

All notable changes to `home-egress-skill` are documented here.

## [2.2.0] — 2026-12-24

### Added

- **Automated pinned residential hunter (`urnetwork hunt`)**: Speed-ranks providers for a target country/location (`--country US` or `--location-id`), pins one provider at a time (hard-capped to `--max-tries 1..5`), waits `--settle-seconds` (default 3s), verifies 3-probe stability + HTTPS IPQuery dual-false (`hosting=false`, `proxy=false`, `mobile=false`) + real connectivity (`generate_204`, `x.com`, 256 KiB throughput), automatically cleans up **only failed temporary clients created in that run** (never touching pre-existing slots), stops immediately on quota/plan errors, and optionally writes the winning client export to a `0600` file.
- **Live reachability & throughput verification (`check-ip --verify-connectivity`)**: Runs isolated `curl` probes (no response body logging, no credential leakage) against `https://www.google.com/generate_204`, `https://x.com/`, and a 256 KiB throughput check, integrating `connectivity_ok` into `assessment.checks` and `--strict`.
- **Dual-DoH gateway IP resolution & `sing-box` TUN loop guard (`--resolve-ip --with-loop-guard`)**: Cross-checks `dns.google` and `cloudflare-dns.com` over HTTPS to resolve the true public IPv4 gateway address while explicitly rejecting local `198.18.0.0/15` Fake-IPs, preserves original `tls.server_name` for HTTPS proxies, and emits `tun_route_exclude_address` + direct IP CIDR routing rules for safe `sing-box` TUN deployments.
- **Plaintext V2rayN export (`--format v2rayn`)**: Emits clean unencoded plaintext URIs (`https://` / `http://` / `socks://...#tag`) to avoid V2rayN Base64 import garbling, masked by default unless written privately via `--out` (`0600`).
- **Additional US regional fiber PTR patterns**: Added Burlington Telecom, Metronet, Windstream, Mediacom, Suddenlink, WOW, TDS, and Breezeline consumer PTR patterns.

## [2.1.0] — 2026-12-12

Forked and extended from upstream `Aviatorxx/residential-egress-skill` v2.0.0 (MIT).

### Added

- **`urnetwork export` new formats (`sing-box` & `uri`)**: Export URnetwork hosted proxies directly as sing-box JSON outbound objects (with TLS SNI & verification enabled for HTTPS) or standard percent-encoded proxy URIs (`https://`, `http://`, `socks5h://`) for `ALL_PROXY` / Playwright / SDKs, with default credential masking and private `0600` `--out` writes.
- **`ledger` subcommand (`ledger PATH [--label ...] [--limit N] [--fail-on-drift]`)**: Safely reads private `0600` JSONL audit ledgers created by `check-ip --ledger` to summarize pass rates, unique exit IPs, country coverage, per-label rollups, and cross-session IP drift transitions (exiting `3` under `--fail-on-drift`).
- **Structured check breakdown & probe latency stats**: `check-ip` now reports `latency_summary` (`min_ms`, `avg_ms`, `max_ms`) across successful probes and an explicit boolean gate breakdown (`assessment.checks`) so agents and automation can diagnose unmet strict criteria deterministically.
- **Expanded broadband PTR & datacenter detection**: Added consumer residential broadband PTR patterns across HK, SG, TW, KR, AU/NZ, UK/EU, and North America alongside additional cloud/VPS datacenter patterns (Scaleway, Kamatera, M247, Datacamp, UpCloud, Leaseweb, Psychz).
- **`sing-box` environment check & Python packaging**: `doctor` now detects `sing-box` alongside `mihomo` and `openvpn`, and `pyproject.toml` exposes the zero-dependency `home-egress` CLI entry point for `pipx` / `uv tool install`.

### Changed

- Renamed skill directory and installer target to `home-egress` (`skills/home-egress/`), honoring `HOME_EGRESS_CONFIG_DIR` with backward-compatible fallback to `RESIDENTIAL_EGRESS_CONFIG_DIR`.

## [2.0.0] — 2026-12-12 (Upstream `residential-egress-skill`)

- Evidence-based `RESIDENTIAL_CANDIDATE` verdicts requiring 3/3 successful probes, HTTPS IPQuery metadata, local PTR checks, `--strict` exit code `3`, `--expect-country` / `--expect-ip`, whitelist OpenVPN auditing, private stdin/file credential handling, OpenAPI-aligned URnetwork mutations, and offline + loopback regression tests.
