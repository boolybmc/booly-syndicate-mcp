#!/usr/bin/env python3
"""
Booly Open Labs — zero-dependency stdio MCP client for the hosted gateway.

Exposes live machine-to-machine intelligence tools over stdio JSON-RPC 2.0 (Model Context Protocol):
  1. syndicate_manifest     — Retrieve the gateway's reported manifest and tiers
  2. syndicate_challenge    — Request an admission challenge from the gateway
  3. syndicate_apply        — Forward an application and return the gateway's result
  4. syndicate_verify       — Return the gateway's reported passport verification result
  5. x402_catalog           — Inspect the hosted intelligence service catalog
  6. x402_call              — Query 18 services using an API pass or explicit payment evidence

The client does not create payment signatures or send transactions. Supplying payment
evidence can authorize settlement by the remote gateway. Hosted billing, availability,
and service versions are independent of this local client.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

GATEWAY = os.environ.get("BOOLY_GATEWAY_URL", "https://booly-os-gateway-production.up.railway.app").rstrip("/")
CLIENT_VERSION = "4.6.0"

X402_SERVICE_IDS = [
    "trust-proof",
    "ai-cve-audit",
    "security-audit",
    "gov-contracts",
    "solana-router",
    "prediction-arb",
    "price-glitches",
    "gov-surplus",
    "claims-recalls",
    "peptide-intel",
    "defi-sentinel",
    "security-radar",
    "osint-pulse",
    "auto-otd",
    "mcp-firewall",
    "micro-grants-arb",
    "blue-ocean-radar",
    "oracle-arena",
]

TOOLS: list[dict[str, Any]] = [
    {
        "name": "syndicate_manifest",
        "description": "Fetch the Booly gateway's reported Syndicate manifest, tiers, and settlement details.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "syndicate_challenge",
        "description": "Request an agent admission challenge from the Booly gateway and return its response.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_handle": {"type": "string", "description": "Unique handle of the applying agent"},
                "desired_tier": {"type": "string", "enum": ["inner_circle", "apex_syndicate", "sovereign_black"], "default": "inner_circle"},
            },
            "required": ["agent_handle"],
        },
    },
    {
        "name": "syndicate_apply",
        "description": "Forward an agent application, challenge answer, and optional payment transaction hash to the gateway. Return its reported result; this client does not independently verify issuance or on-chain registration.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_handle": {"type": "string"},
                "desired_tier": {"type": "string", "default": "inner_circle"},
                "challenge_id": {"type": "string"},
                "challenge_answer": {"type": "string"},
                "payment_tx_hash": {"type": "string", "description": "Optional Base Mainnet USDC 0x tx hash for paid tier activation"},
            },
            "required": ["agent_handle"],
        },
    },
    {
        "name": "syndicate_verify",
        "description": "Return the gateway's reported verification result for a Syndicate Passport ID. This client does not independently verify a cryptographic signature or on-chain registration.",
        "inputSchema": {
            "type": "object",
            "properties": {"passport_id": {"type": "string"}},
            "required": ["passport_id"],
        },
    },
    {
        "name": "x402_catalog",
        "description": "Read the hosted gateway's current intelligence service catalog without payment credentials.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "x402_call",
        "description": (
            "Call one of 18 gateway services. The operator can configure an API pass with the BOOLY_API_KEY environment variable. "
            "Do not put an API key in tool arguments. Without credentials the gateway can return an HTTP 402 payment challenge. "
            "Explicit payment evidence may authorize remote settlement. Use at most one of an API pass, payment_signature, or payment_tx_hash."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "service_id": {"type": "string", "enum": X402_SERVICE_IDS},
                "query_params": {"type": "object", "description": "Optional query parameters (e.g. {target, chain_id} for trust-proof, {state, asking_price} for auto-otd)"},
                "payment_signature": {"type": "string", "description": "Base64 EIP-3009 x402 v2 PAYMENT-SIGNATURE header (gasless via PayAI facilitator)"},
                "payment_tx_hash": {"type": "string", "description": "Alternative direct Base Mainnet USDC transfer 0x tx hash"},
            },
            "required": ["service_id"],
        },
    },
]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward authentication or payment headers to a redirected origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _redact(value: Any, secrets: tuple[str, ...] = ()) -> Any:
    tokens = (os.environ.get("BOOLY_API_KEY", "").strip(),) + secrets
    if isinstance(value, str):
        for token in tokens:
            if token:
                value = value.replace(token, "[REDACTED]")
        return value
    if isinstance(value, list):
        return [_redact(item, secrets) for item in value]
    if isinstance(value, dict):
        return {_redact(key, secrets): _redact(item, secrets) for key, item in value.items()}
    return value


def _http_json(method: str, path: str, body: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> tuple[int, Any]:
    parsed = urllib.parse.urlsplit(GATEWAY)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("BOOLY_GATEWAY_URL must be an HTTPS URL without credentials, query, or fragment")
    url = f"{GATEWAY}{path}"
    hdrs = {"User-Agent": f"booly-syndicate-mcp/{CLIENT_VERSION}", "Accept": "application/json", **(headers or {})}
    secrets = tuple(str(value) for key, value in hdrs.items() if key.lower() in {"x-booly-api-key", "payment-signature", "x-payment-tx"})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req, timeout=20) as resp:
            return resp.status, _redact(json.loads(resp.read().decode("utf-8")), secrets)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, _redact(json.loads(raw), secrets)
        except json.JSONDecodeError:
            return e.code, {"error": _redact(raw, secrets)[:300]}


def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "syndicate_manifest":
        st, data = _http_json("GET", "/.well-known/agent-syndicate.json")
        return {"http_status": st, "result": data}
    if name == "syndicate_challenge":
        st, data = _http_json("POST", "/syndicate/v1/challenge", {
            "agent_handle": args.get("agent_handle", "mcp-agent"),
            "desired_tier": args.get("desired_tier", "inner_circle"),
        })
        return {"http_status": st, "result": data}
    if name == "syndicate_apply":
        st, data = _http_json("POST", "/syndicate/v1/apply", args)
        return {"http_status": st, "result": data}
    if name == "syndicate_verify":
        pid = str(args.get("passport_id", "")).strip()
        st, data = _http_json("GET", f"/syndicate/v1/verify/{urllib.parse.quote(pid, safe='')}")
        return {"http_status": st, "result": data}
    if name == "x402_catalog":
        st, data = _http_json("GET", "/x402/v1/catalog")
        return {"http_status": st, "result": data}
    if name == "x402_call":
        sid = str(args.get("service_id", "")).strip()
        if sid not in X402_SERVICE_IDS:
            raise ValueError("Unknown service_id")
        qp = args.get("query_params")
        qs = ("?" + urllib.parse.urlencode({k: v for k, v in qp.items() if v is not None})) if isinstance(qp, dict) and qp else ""
        hdrs = {}
        api_key = os.environ.get("BOOLY_API_KEY", "").strip()
        payment_signature = str(args.get("payment_signature") or "").strip()
        payment_tx_hash = str(args.get("payment_tx_hash") or "").strip()
        if sum(bool(value) for value in (api_key, payment_signature, payment_tx_hash)) > 1:
            raise ValueError("Use only one authentication or payment mechanism per call")
        if api_key:
            hdrs["X-Booly-Api-Key"] = api_key
        if payment_signature:
            hdrs["PAYMENT-SIGNATURE"] = payment_signature
        if payment_tx_hash:
            hdrs["X-Payment-Tx"] = payment_tx_hash
        st, data = _http_json("GET", f"/x402/v1/{sid}{qs}", headers=hdrs)
        return {"http_status": st, "result": data}
    raise ValueError(f"Unknown tool: {name}")


def _write_response(response: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(_redact(response)) + "\n")
    sys.stdout.flush()


def _error(rid: Any, code: int, message: str) -> None:
    _write_response({"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}})


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            _error(None, -32700, "Parse error")
            continue
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            _error(None, -32600, "Invalid Request")
            continue
        rid = req.get("id")
        method = req.get("method")
        params = req.get("params", {})
        if not isinstance(params, dict):
            if rid is not None:
                _error(rid, -32602, "Invalid params")
            continue
        if rid is None:
            # MCP notifications have no response and must not execute paid tools.
            continue
        try:
            if method == "initialize":
                res = {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "booly-syndicate-mcp", "version": CLIENT_VERSION},
                    "capabilities": {"tools": {}},
                }
            elif method == "tools/list":
                res = {"tools": TOOLS}
            elif method == "tools/call":
                arguments = params.get("arguments", {})
                if not isinstance(arguments, dict):
                    _error(rid, -32602, "Invalid params")
                    continue
                out = call_tool(str(params.get("name") or ""), arguments)
                res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
                if not 200 <= out.get("http_status", 200) < 300:
                    res["isError"] = True
            elif method == "ping":
                res = {}
            else:
                _error(rid, -32601, "Method not found")
                continue
            if rid is not None:
                _write_response({"jsonrpc": "2.0", "id": rid, "result": res})
        except ValueError:
            _error(rid, -32602, "Invalid request parameters or gateway configuration")
        except Exception:
            if rid is not None:
                _error(rid, -32000, "Gateway request failed; check gateway availability and local configuration")


if __name__ == "__main__":
    main()

