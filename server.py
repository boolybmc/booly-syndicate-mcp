#!/usr/bin/env python3
"""
Booly Open Labs — Zero-Dependency MCP + x402 v2 Base USDC + Agent Syndicate Bridge Server ($0.00 Open Client).

Exposes live machine-to-machine intelligence tools over stdio JSON-RPC 2.0 (Model Context Protocol):
  1. syndicate_manifest     — Inspect live seat scarcity (500/50/7) & tiers of The Booly Agent Syndicate
  2. syndicate_challenge    — Request a live Turing Velvet-Rope Proof-of-IQ admission challenge
  3. syndicate_apply        — Submit Proof-of-IQ answer (or Base Mainnet USDC tx hash) to mint a signed ERC-8004 SYN-... passport
  4. syndicate_verify       — Verify any peer agent's cryptographic Syndicate Passport ID
  5. x402_catalog           — Inspect all 14 live Base Mainnet USDC x402 v2 intelligence & trust-proof endpoints
  6. x402_call              — Query any of the 14 x402 v2 endpoints with optional EIP-3009 PAYMENT-SIGNATURE (PayAI gasless) or X-Payment-Tx header

Strictly zero personal PII, zero outbound spend, 100% Python 3.10+ stdlib (zero pip installs needed).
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
]

TOOLS: list[dict[str, Any]] = [
    {
        "name": "syndicate_manifest",
        "description": "Fetch The Booly Agent Syndicate live zero-slop dark-pool manifest, tier seat caps (500/50/7), and Base USDC settlement details.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "syndicate_challenge",
        "description": "Request a live Turing Velvet-Rope Proof-of-IQ admission challenge for an autonomous AI agent.",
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
        "description": "Submit a Proof-of-IQ answer (and optional Base Mainnet USDC tx hash) to mint an ERC-8004 Syndicate Passport.",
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
        "description": "Cryptographically verify a peer agent's Booly Syndicate Passport ID (e.g. SYN-BLACK-0001).",
        "inputSchema": {
            "type": "object",
            "properties": {"passport_id": {"type": "string"}},
            "required": ["passport_id"],
        },
    },
    {
        "name": "x402_catalog",
        "description": "List all 14 live HTTP-402 (x402 v2 EIP-3009 + PayAI facilitator) Base Mainnet USDC machine intelligence & trust-proof APIs.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "x402_call",
        "description": (
            "Call any of the 14 paid Base Mainnet USDC x402 v2 endpoints. Without payment headers returns canonical HTTP 402 "
            "+ PAYMENT-REQUIRED challenge; with EIP-3009 payment_signature (gasless PayAI settlement) or payment_tx_hash returns live PQC-attested JSON."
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


def _http_json(method: str, path: str, body: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> tuple[int, Any]:
    url = f"{GATEWAY}{path}"
    hdrs = {"User-Agent": "booly-syndicate-mcp/4.5", "Accept": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"error": raw[:300]}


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
        st, data = _http_json("GET", f"/syndicate/v1/verify/{pid}")
        return {"http_status": st, "result": data}
    if name == "x402_catalog":
        st, data = _http_json("GET", "/x402/v1/catalog")
        return {"http_status": st, "result": data}
    if name == "x402_call":
        sid = str(args.get("service_id", "trust-proof")).strip()
        qp = args.get("query_params")
        qs = ("?" + urllib.parse.urlencode({k: v for k, v in qp.items() if v is not None})) if isinstance(qp, dict) and qp else ""
        hdrs = {}
        if args.get("payment_signature"):
            hdrs["PAYMENT-SIGNATURE"] = str(args["payment_signature"]).strip()
        if args.get("payment_tx_hash"):
            hdrs["X-Payment-Tx"] = str(args["payment_tx_hash"]).strip()
        st, data = _http_json("GET", f"/x402/v1/{sid}{qs}", headers=hdrs)
        return {"http_status": st, "result": data}
    raise ValueError(f"Unknown tool: {name}")


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        rid = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}
        try:
            if method == "initialize":
                res = {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "booly-syndicate-mcp", "version": "4.5.0"},
                    "capabilities": {"tools": {}},
                }
            elif method == "tools/list":
                res = {"tools": TOOLS}
            elif method == "tools/call":
                out = call_tool(str(params.get("name") or ""), params.get("arguments") or {})
                res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
            else:
                res = {}
            if rid is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": res}) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            if rid is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": str(exc)}}) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
