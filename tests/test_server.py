"""Offline client contract tests. No network requests or payment settlements."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"BOOLY_API_KEY": ""})
        self.env.start()
        self.addCleanup(self.env.stop)

    def run_stdio(self, requests):
        result = subprocess.run(
            [sys.executable, str(ROOT / "server.py")],
            input=requests, text=True, capture_output=True,
            env={**os.environ, "BOOLY_API_KEY": "bly_test_dummy_do_not_use"},
            timeout=5, check=True,
        )
        self.assertEqual(result.stderr, "")
        self.assertNotIn("bly_test_dummy_do_not_use", result.stdout)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def test_malformed_line_then_initialize_and_catalog(self):
        result = self.run_stdio(
            '{not-json}\n'
            '{"jsonrpc":"2.0","id":1,"method":"initialize"}\n'
            '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
            '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
        )
        self.assertEqual(result[0]["error"]["code"], -32700)
        self.assertIsNone(result[0]["id"])
        self.assertEqual(result[1]["result"]["serverInfo"]["version"], "4.6.0")
        tools = result[2]["result"]["tools"]
        self.assertEqual(len(tools), 6)
        tool = next(x for x in tools if x["name"] == "x402_call")
        enum = tool["inputSchema"]["properties"]["service_id"]["enum"]
        self.assertEqual(len(set(enum)), 18)
        self.assertTrue({"mcp-firewall", "micro-grants-arb", "blue-ocean-radar", "oracle-arena"} <= set(enum))
        self.assertNotIn("api_key", tool["inputSchema"]["properties"])

    def test_bad_request_and_params_continue(self):
        result = self.run_stdio(
            '[]\n'
            '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":[1]}\n'
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"arguments":[1]}}\n'
            '{"jsonrpc":"2.0","id":3,"method":"missing"}\n'
            '{"jsonrpc":"2.0","id":4,"method":"ping"}\n'
        )
        self.assertEqual([x["error"]["code"] for x in result[:4]], [-32600, -32602, -32602, -32601])
        self.assertEqual(result[4]["result"], {})

    @patch("server.urllib.request.build_opener")
    def test_api_pass_header_and_response_redaction(self, build):
        key = "bly_test_dummy_7f1c"
        build.return_value.open.return_value = FakeResponse({"ok": True, "echo": key})
        with patch.dict(os.environ, {"BOOLY_API_KEY": key}):
            out = server.call_tool("x402_call", {"service_id": "oracle-arena"})
        req = build.return_value.open.call_args.args[0]
        headers = {k.lower(): v for k, v in req.header_items()}
        self.assertEqual(headers["x-booly-api-key"], key)
        self.assertNotIn(key, req.full_url)
        self.assertNotIn("payment-signature", headers)
        self.assertEqual(out["result"], {"ok": True, "echo": "[REDACTED]"})
        self.assertEqual(build.return_value.open.call_count, 1)

    @patch("server._http_json")
    def test_api_pass_not_sent_to_discovery(self, http):
        http.return_value = (200, {})
        with patch.dict(os.environ, {"BOOLY_API_KEY": "bly_test_dummy"}):
            server.call_tool("x402_catalog", {})
        self.assertEqual(http.call_args.args, ("GET", "/x402/v1/catalog"))
        self.assertEqual(http.call_args.kwargs, {})

    @patch("server._http_json")
    def test_mixed_auth_and_unknown_service_make_no_request(self, http):
        with patch.dict(os.environ, {"BOOLY_API_KEY": "bly_test_dummy"}):
            with self.assertRaises(ValueError):
                server.call_tool("x402_call", {"service_id": "oracle-arena", "payment_signature": "dummy"})
        with self.assertRaises(ValueError):
            server.call_tool("x402_call", {"service_id": "../../admin"})
        with self.assertRaises(ValueError):
            server.call_tool("x402_call", {})
        http.assert_not_called()

    @patch("server.urllib.request.build_opener")
    def test_two_payment_mechanisms_make_no_request(self, build):
        with self.assertRaises(ValueError):
            server.call_tool("x402_call", {
                "service_id": "oracle-arena",
                "payment_signature": "dummy-signature",
                "payment_tx_hash": "dummy-transaction-hash",
            })
        build.assert_not_called()

    @patch("server.urllib.request.build_opener")
    def test_refused_redirect_is_tool_error_and_stdio_continues(self, build):
        build.return_value.open.side_effect = urllib.error.HTTPError(
            "https://example.test", 302, "redirect refused",
            {"Location": "https://other.test"}, io.BytesIO(b'{"error":"redirect"}')
        )
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "x402_call", "arguments": {"service_id": "oracle-arena"}}})
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(request + '\n{"jsonrpc":"2.0","id":2,"method":"ping"}\n')), contextlib.redirect_stdout(output):
            server.main()
        result = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertTrue(result[0]["result"]["isError"])
        payload = json.loads(result[0]["result"]["content"][0]["text"])
        self.assertEqual(payload["http_status"], 302)
        self.assertEqual(result[1]["result"], {})
        self.assertEqual(build.return_value.open.call_count, 1)

    @patch("server.urllib.request.build_opener")
    def test_http_error_redacts_before_truncating(self, build):
        key = "bly_test_" + "x" * 400
        build.return_value.open.side_effect = urllib.error.HTTPError(
            "https://example.test", 401, "denied", {}, io.BytesIO(("prefix " + key).encode())
        )
        with patch.dict(os.environ, {"BOOLY_API_KEY": key}):
            out = server.call_tool("x402_call", {"service_id": "oracle-arena"})
        self.assertEqual(out["http_status"], 401)
        self.assertEqual(out["result"]["error"], "prefix [REDACTED]")

    @patch("server._http_json")
    def test_exception_does_not_echo_secret_and_loop_survives(self, http):
        key = "bly_test_dummy_secret"
        http.side_effect = RuntimeError("upstream echoed " + key)
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "x402_call", "arguments": {"service_id": "oracle-arena"}}})
        output = io.StringIO()
        with patch.dict(os.environ, {"BOOLY_API_KEY": key}), patch("sys.stdin", io.StringIO(request + '\n{"jsonrpc":"2.0","id":2,"method":"ping"}\n')), contextlib.redirect_stdout(output):
            server.main()
        self.assertNotIn(key, output.getvalue())
        results = [json.loads(x) for x in output.getvalue().splitlines()]
        self.assertEqual(results[0]["error"]["code"], -32000)
        self.assertEqual(results[1]["result"], {})

    @patch("server._http_json")
    def test_http_failure_is_tool_error(self, http):
        http.return_value = (402, {"error": "payment required"})
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "x402_call", "arguments": {"service_id": "oracle-arena"}}})
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(request)), contextlib.redirect_stdout(output):
            server.main()
        self.assertTrue(json.loads(output.getvalue())["result"]["isError"])

    @patch("server._http_json")
    def test_notification_does_not_execute_paid_tool(self, http):
        request = json.dumps({"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "x402_call", "arguments": {"service_id": "oracle-arena"}}})
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(request)), contextlib.redirect_stdout(output):
            server.main()
        http.assert_not_called()
        self.assertEqual(output.getvalue(), "")

    @patch("server.urllib.request.build_opener")
    def test_http_gateway_rejected_before_credentials_leave(self, build):
        with patch("server.GATEWAY", "http://example.test"), self.assertRaises(ValueError):
            server._http_json("GET", "/x402/v1/oracle-arena", headers={"X-Booly-Api-Key": "dummy"})
        build.assert_not_called()

    def test_redirects_refused(self):
        self.assertIsNone(server._NoRedirect().redirect_request(None, None, 302, "moved", {}, "https://other.test"))

    def test_local_metadata_agrees(self):
        metadata = json.loads((ROOT / "mcp.json").read_text())
        self.assertEqual(metadata["version"], server.CLIENT_VERSION)
        self.assertEqual(metadata["x402_endpoints_count"], 18)
        self.assertEqual(len(metadata["x402_services"]), 18)


if __name__ == "__main__":
    unittest.main()
