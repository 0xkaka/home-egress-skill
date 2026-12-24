"""Offline regression tests for v2.2.0 enhancements in home-egress-skill."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_egress import egress
from test_v2 import IP, META, PC, cli

PC_SOCKS = {
    **PC,
    "socks_proxy_url": "socks5h://proxy.bringyour.com:1080",
}

CONN_OK = {
    "ok": True,
    "generate_204": {"url": "https://www.google.com/generate_204", "expected_statuses": [204], "http_status": 204, "ok": True, "latency_ms": 180, "bytes": 0, "kbps": 0.0, "error": None},
    "x_com": {"url": "https://x.com/", "expected_statuses": [200, 301, 302], "http_status": 200, "ok": True, "latency_ms": 260, "bytes": 4096, "kbps": 15.0, "error": None},
    "speed_test": {"url": "https://speed.cloudflare.com/__down?bytes=262144", "expected_statuses": [200], "http_status": 200, "ok": True, "latency_ms": 420, "bytes": 262144, "kbps": 609.5, "error": None},
    "speed_kbps": 609.5,
}

CONN_FAIL = {
    **CONN_OK,
    "ok": False,
    "x_com": {"url": "https://x.com/", "expected_statuses": [200, 301, 302], "http_status": 403, "ok": False, "latency_ms": 300, "bytes": 0, "kbps": 0.0, "error": "Unexpected HTTP 403"},
}


class TestV22ExportsAndDoH(unittest.TestCase):
    def test_v2rayn_plaintext_export_and_masking(self) -> None:
        masked = egress.format_proxy_export(PC, fmt="v2rayn", protocol="https", name="US-Home-Clean", reveal=False)
        self.assertEqual(masked["snippet"], "https://***:@proxy.bringyour.com:443#US-Home-Clean")
        self.assertNotIn(PC["auth_token"], masked["snippet"])

        revealed = egress.format_proxy_export(
            PC_SOCKS, fmt="v2rayn", protocol="socks5", name="URnetwork-US-Clean", reveal=True
        )
        self.assertTrue(revealed["snippet"].startswith(f"socks://{PC_SOCKS['auth_token']}:@proxy.bringyour.com:1080#"))
        self.assertTrue(revealed["snippet"].endswith("#URnetwork-US-Clean"))

    def test_singbox_resolve_ip_preserves_sni_and_loop_guard(self) -> None:
        self.assertTrue(egress.is_fake_ip("198.18.0.1"))
        self.assertTrue(egress.is_fake_ip("198.19.255.254"))
        self.assertFalse(egress.is_fake_ip("8.8.8.8"))

        with self.assertRaises(egress.InputError):
            egress.format_proxy_export(PC, fmt="sing-box", protocol="https", resolved_ip="198.18.0.5")
        with self.assertRaises(egress.InputError):
            egress.format_proxy_export(PC, fmt="sing-box", protocol="https", with_loop_guard=True)

        exported = egress.format_proxy_export(
            PC,
            fmt="sing-box",
            protocol="https",
            name="UR-US",
            reveal=True,
            resolved_ip="203.0.114.9",
            with_loop_guard=True,
        )
        obj = json.loads(exported["snippet"])
        self.assertEqual(obj["outbound"]["server"], "203.0.114.9")
        self.assertEqual(obj["outbound"]["tls"]["server_name"], "proxy.bringyour.com")
        self.assertEqual(obj["tun_route_exclude_address"], ["203.0.114.9/32"])
        self.assertEqual(obj["direct_route_rule"], {"ip_cidr": ["203.0.114.9/32"], "outbound": "direct"})

    def test_cli_export_resolve_ip_and_loop_guard_to_private_file(self) -> None:
        response = {"clients": [{"client_id": "id", "proxy_client": PC}]}
        doh_res = {
            "hostname": "proxy.bringyour.com",
            "resolved_ip": "104.21.45.9",
            "matched_both": True,
            "google_ips": ["104.21.45.9"],
            "cloudflare_ips": ["104.21.45.9"],
        }
        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(os.environ, URNETWORK_API_KEY="private"),
            patch.object(egress, "urnetwork_request", return_value=(200, response)),
            patch.object(egress, "resolve_host_doh_dual", return_value=doh_res),
        ):
            dest = Path(d) / "sb-loop.json"
            code, r = cli(
                "urnetwork",
                "export",
                "--client-id",
                "id",
                "--format",
                "sing-box",
                "--resolve-ip",
                "--with-loop-guard",
                "--out",
                str(dest),
            )
            self.assertEqual(code, 0)
            self.assertTrue(r["ok"])
            self.assertEqual(r["route_exclude_address"], ["104.21.45.9/32"])
            self.assertNotIn(PC["auth_token"], json.dumps(r))
            written = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(written["outbound"]["server"], "104.21.45.9")
            self.assertEqual(written["outbound"]["tls"]["server_name"], "proxy.bringyour.com")
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)


class TestV22ConnectivityAndHunt(unittest.TestCase):
    def test_check_ip_verify_connectivity_pass_and_strict_fail(self) -> None:
        samples = [(IP, 110, None), (IP, 120, None), (IP, 130, None)]
        with (
            patch.object(egress, "probe_exit_ip_once", side_effect=samples),
            patch.object(egress, "lookup_ip_metadata", return_value=META),
            patch.object(egress, "run_connectivity_suite", return_value=CONN_OK),
        ):
            code, r = cli("check-ip", "--expect-country", "US", "--interval", "0", "--verify-connectivity", "--strict")
        self.assertEqual(code, 0)
        self.assertTrue(r["ok"])
        self.assertTrue(r["assessment"]["checks"]["connectivity_ok"])
        self.assertEqual(r["connectivity"]["speed_kbps"], 609.5)

        with (
            patch.object(egress, "probe_exit_ip_once", side_effect=samples),
            patch.object(egress, "lookup_ip_metadata", return_value=META),
            patch.object(egress, "run_connectivity_suite", return_value=CONN_FAIL),
        ):
            code2, r2 = cli("check-ip", "--expect-country", "US", "--interval", "0", "--verify-connectivity", "--strict")
        self.assertEqual(code2, 3)
        self.assertFalse(r2["ok"])
        self.assertFalse(r2["assessment"]["checks"]["connectivity_ok"])

    def test_urnetwork_hunt_dry_run_and_bounds(self) -> None:
        code, r = cli("urnetwork", "hunt", "--country", "US", "--dry-run")
        self.assertEqual(code, 0)
        self.assertTrue(r["dry_run"])
        self.assertEqual(r["max_tries"], 5)

        self.assertEqual(cli("urnetwork", "hunt", "--country", "US", "--max-tries", "6", "--dry-run")[0], 2)
        self.assertEqual(cli("urnetwork", "hunt", "--country", "US", "--out", "/tmp/x", "--dry-run")[0], 2)
        self.assertEqual(
            cli("urnetwork", "hunt", "--country", "US", "--export-format", "sing-box", "--with-loop-guard", "--dry-run")[0],
            2,
        )

    def test_urnetwork_hunt_screens_cleans_failed_temp_and_exports_winner(self) -> None:
        dc_meta = {**META, "isp": "Amazon AWS", "hosting": True, "reverse": "ec2.amazonaws.com"}
        clean_meta = {
            **META,
            "countryCode": "US",
            "city": "Burlington",
            "isp": "Burlington Telecom",
            "reverse": "cpe-1.burlingtontelecom.net",
        }
        removed_ids = []

        def fake_api(method, path, token=None, body=None, timeout=20):
            if path == "/network/provider-locations":
                return 200, {"locations": [{"location_id": "loc-us", "location_type": "country", "name": "United States", "country_code": "US", "provider_count": 500, "stable": True}]}
            if path == "/network/find-providers2":
                return 200, {
                    "providers": [
                        {"client_id": "prov-dc", "tier": 0, "has_estimated_bytes_per_second": True, "estimated_bytes_per_second": 9_000_000},
                        {"client_id": "prov-res", "tier": 0, "has_estimated_bytes_per_second": True, "estimated_bytes_per_second": 7_000_000},
                    ]
                }
            if path == "/network/auth-client":
                target = body["proxy_config"]["initial_device_state"]["location"]["connect_location_id"]["client_id"]
                cid = "temp-1" if target == "prov-dc" else "temp-2"
                return 200, {"client_id": cid, "proxy_config_result": {**PC, "https_proxy_url": f"https://tok.{cid}.bringyour.com:443"}}
            if path == "/network/remove-client":
                removed_ids.append(body["client_id"])
                return 200, {}
            raise AssertionError(f"Unexpected call: {method} {path}")

        def fake_probe(proxy, proxy_user, timeout, endpoint):
            if "temp-1" in (proxy or ""):
                return ("54.1.2.3", 80, None)
            return (IP, 120, None)

        def fake_meta(ip_str, timeout=15):
            return dc_meta if ip_str == "54.1.2.3" else clean_meta

        with (
            tempfile.TemporaryDirectory() as d,
            patch.dict(os.environ, URNETWORK_API_KEY="secret-urn-key"),
            patch.object(egress, "urnetwork_request", side_effect=fake_api),
            patch.object(egress, "probe_exit_ip_once", side_effect=fake_probe),
            patch.object(egress, "lookup_ip_metadata", side_effect=fake_meta),
            patch.object(egress, "run_connectivity_suite", return_value=CONN_OK),
        ):
            dest = Path(d) / "winner.txt"
            code, r = cli(
                "urnetwork",
                "hunt",
                "--country",
                "US",
                "--settle-seconds",
                "0",
                "--interval",
                "0",
                "--export-format",
                "v2rayn",
                "--out",
                str(dest),
            )
            self.assertEqual(code, 0)
            self.assertTrue(r["ok"])
            self.assertEqual(r["tries_used"], 2)
            self.assertEqual(r["winner"]["client_id"], "temp-2")
            self.assertEqual(r["winner"]["isp"], "Burlington Telecom")
            self.assertEqual(removed_ids, ["temp-1"])
            self.assertNotIn(PC["auth_token"], json.dumps(r))
            self.assertNotIn("secret-urn-key", json.dumps(r))
            self.assertTrue(dest.read_text(encoding="utf-8").startswith(f"https://{PC['auth_token']}:@proxy.bringyour.com:443#URnetwork-US-Burlington-Burlington-Telecom-Clean"))
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o600)

    def test_urnetwork_hunt_stops_on_quota_without_removing_existing(self) -> None:
        removed_ids = []

        def fake_api(method, path, token=None, body=None, timeout=20):
            if path == "/network/find-providers2":
                return 200, {"providers": [{"client_id": "prov-1", "tier": 0}]}
            if path == "/network/auth-client":
                return 200, {"error": {"client_limit_exceeded": True, "message": "Max 5 active proxies"}}
            if path == "/network/remove-client":
                removed_ids.append(body["client_id"])
                return 200, {}
            raise AssertionError(f"Unexpected call: {method} {path}")

        with (
            patch.dict(os.environ, URNETWORK_API_KEY="secret-urn-key"),
            patch.object(egress, "urnetwork_request", side_effect=fake_api),
        ):
            code, r = cli("urnetwork", "hunt", "--location-id", "loc-us", "--settle-seconds", "0")
        self.assertEqual(code, 1)
        self.assertFalse(r["ok"])
        self.assertEqual(removed_ids, [])

    def test_urnetwork_hunt_all_fail_cleans_temps_and_exits_3(self) -> None:
        dc_meta = {**META, "isp": "Vultr Holdings", "hosting": True, "reverse": "node.vultr.com"}
        removed_ids = []

        def fake_api(method, path, token=None, body=None, timeout=20):
            if path == "/network/find-providers2":
                return 200, {"providers": [{"client_id": "p1", "tier": 0}, {"client_id": "p2", "tier": 0}]}
            if path == "/network/auth-client":
                cid = f"temp-{len(removed_ids) + 1}"
                return 200, {"client_id": cid, "proxy_config_result": PC}
            if path == "/network/remove-client":
                removed_ids.append(body["client_id"])
                return 200, {}
            raise AssertionError(f"Unexpected call: {method} {path}")

        with (
            patch.dict(os.environ, URNETWORK_API_KEY="secret-urn-key"),
            patch.object(egress, "urnetwork_request", side_effect=fake_api),
            patch.object(egress, "probe_exit_ip_once", return_value=("45.32.1.1", 90, None)),
            patch.object(egress, "lookup_ip_metadata", return_value=dc_meta),
        ):
            code, r = cli(
                "urnetwork", "hunt", "--location-id", "loc-us", "--max-tries", "2", "--settle-seconds", "0", "--interval", "0"
            )
        self.assertEqual(code, 3)
        self.assertFalse(r["ok"])
        self.assertEqual(removed_ids, ["temp-1", "temp-2"])
        self.assertEqual(len(r["attempts"]), 2)


if __name__ == "__main__":
    unittest.main()
