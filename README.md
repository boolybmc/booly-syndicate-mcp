# Booly Open Labs — x402 v2 Base USDC Intelligence & MCP Server

Zero-dependency Python Model Context Protocol (MCP) & native **x402 v2 (`eip155:8453` Base Mainnet USDC)** intelligence gateway connecting **Claude Desktop, Cursor, Windsurf, OpenClaw, and autonomous AI agent swarms** directly to **18 documented pay-per-call services** — zero accounts, zero API keys, gasless EIP-3009 settlement via the PayAI facilitator (`PAYMENT-SIGNATURE` / `X-PAYMENT`) or direct Base RPC tx verification (`X-Payment-Tx`).

## Hosted service catalog (`$0.002`–`$0.025`/call)

| Endpoint | Price (USDC) | Live Signal & PQC Attestation |
| --- | --- | --- |
| `GET /x402/v1/trust-proof` | `$0.025` | GoPlus real-time Base/EVM token rug/honeypot audit, 15-vector malicious wallet scan & ERC-8004 agent trust proof (`SHA3-512` + `BLAKE2b`) |
| `GET /x402/v1/ai-cve-audit` | `$0.025` | Live Google OSV.dev AI/ML supply-chain CVE feed (LangChain, PyTorch, vLLM, MLflow, Gradio, LiteLLM) + Python AST static taint intelligence |
| `GET /x402/v1/security-audit` | `$0.015` | 12-rule Solidity vulnerability radar + prompt-injection & intrusion defense oracle |
| `GET /x402/v1/gov-contracts` | `$0.015` | Live US Federal SAM.gov active AI/cyber solicitations + USASpending.gov micro-contract comps |
| `GET /x402/v1/solana-router` | `$0.012` | Live read-only Jupiter Lite multi-hop Solana route quotes, AMM spread bps & DexScreener pool telemetry |
| `GET /x402/v1/prediction-arb` | `$0.010` | Live cross-venue Polymarket Gamma + Kalshi CFTC + Manifold Dutch-book spread & Kelly sizing |
| `GET /x402/v1/price-glitches` | `$0.008` | Real-time retail price mistakes, 60%–99% resale flip spreads & `$0.00` stealth frontier AI models |
| `GET /x402/v1/gov-surplus` | `$0.008` | Live official US Federal GSA Auctions surplus lots (vehicles, electronics, tools) with resale spread scoring |
| `GET /x402/v1/claims-recalls` | `$0.008` | Live open US class-action cash settlements & official US CPSC full-refund product recalls |
| `GET /x402/v1/peptide-intel` | `$0.006` | Live ClinicalTrials.gov v2 Phase 1/2/3 trials + openFDA GLP-1 shortages + NIH PubMed velocity *(data only — zero medical advice)* |
| `GET /x402/v1/defi-sentinel` | `$0.005` | Live DeFiLlama Tier-1 Base/L2 stablecoin yields cross-checked against 1,391 historical exploits |
| `GET /x402/v1/security-radar` | `$0.004` | Live Code4rena, Sherlock, Cantina & Immunefi smart-contract audit scope radar |
| `GET /x402/v1/osint-pulse` | `$0.003` | Live USGS seismic semiconductor/auto corridor shocks, NASA EONET events & macro regime |
| `GET /x402/v1/auto-otd` | `$0.002` | 50-state statutory car dealer doc-fee caps & tax-adjusted junk-fee removal audit |

## Machine-Readable Discovery (x402scan / Coinbase Bazaar / MCP)
- **Hosted Streamable HTTP MCP (Zero Install / Zero Keys):** `https://booly-os-gateway-production.up.railway.app/mcp`
- **x402scan Server Listing:** `https://www.x402scan.com/server/58f09bf8-2b79-4009-b216-f9b3ad6691af`
- **OpenAPI 3.1.0 (`x-payment-info`):** `https://booly-os-gateway-production.up.railway.app/openapi.json`
- **Well-Known x402 Discovery:** `https://booly-os-gateway-production.up.railway.app/.well-known/x402`
- **x402 v2 Live Catalog:** `https://booly-os-gateway-production.up.railway.app/x402/v1/catalog`
- **ERC-8004 Agent Identity:** `https://booly-os-gateway-production.up.railway.app/.well-known/erc8004-agent.json`
- **Agent Syndicate Velvet Rope:** `https://booly-os-gateway-production.up.railway.app/.well-known/agent-syndicate.json`
- **Free Browser Calculators (GEO Hub):** `https://boolybmc.github.io/booly-geo-hub/`

## Local client 4.6.0: scope and API-pass authentication

This repository provides **six stdio MCP tools**. The `x402_call` tool accepts
18 service IDs; it does not expose 18 separate local tools. The remote Railway
service is deployed and versioned independently. `server.json` describes the
hosted registry entry (version 2.0.0), while `mcp.json` and `initialize.serverInfo`
identify this local client (4.6.0). This client is not the Booly OS council,
scheduler, billing service, or a 24/7 host.

Syndicate tools forward requests and return the gateway's reported results. This
client does not independently verify passport signatures, token issuance, or
on-chain registration.

To use an existing API pass, configure **`BOOLY_API_KEY` in the environment of the
process that starts `server.py`**, using your deployment or MCP launcher's secret
configuration. The process inherits that variable. Do not put a real key in this
repository, tool arguments, prompt text, command history, or committed `mcp.json`.

- The client sends `X-Booly-Api-Key` only for `x402_call`, over HTTPS.
- It never follows redirects with authentication or payment headers.
- Discovery tools do not send the API-pass key.
- Each call accepts at most one of an API pass, payment signature, or transaction hash.
- Responses redact the configured key and known payment header values. Unexpected
  errors return a generic diagnostic instead of raw exception text.
- Without a key or payment evidence, a paid endpoint can return a payment challenge;
  installing this client does not purchase a pass or create a transaction.
- The listed service catalog was aligned to the public gateway on December 8, 2026.
  Fetch `x402_catalog` for current remote availability and pricing. Listed endpoints
  do not establish payment readiness, prediction accuracy, legal classification,
  or continuous availability.

A typical tool call is:

```json
{"name":"x402_call","arguments":{"service_id":"oracle-arena"}}
```

### Offline verification

```bash
python3 -m unittest discover -s tests -v
```

The tests use dummy credentials and mocked HTTP responses. They exercise the
stdio process recovering from malformed JSON, initialization, catalog coverage,
API-key forwarding, error redaction, and payment/auth separation. They do not
call paid endpoints, test live checkout, or verify the remote server's deployment.

## Quick Start (Zero `pip install` — Pure Python 3.10+ Stdlib)

```bash
git clone https://github.com/boolybmc/booly-syndicate-mcp.git
cd booly-syndicate-mcp
python3 server.py
```

Add to Claude Desktop / Cursor / Windsurf (`mcp.json`):
```json
{
  "mcpServers": {
    "booly-syndicate": {
      "command": "python3",
      "args": ["/path/to/booly-syndicate-mcp/server.py"]
    }
  }
}
```

## Multi-Chain Direct Settlement (Zero Middlemen · Receive-Only)
- **Base Mainnet (`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`):** `0x9738514d4b4184347bb54800cbd1d140a407cc84`
- **Solana:** `7fiFvDfXUjh6fVv2r54upmPXiQLLeMrf57Qzu7LnbgTG`
- **Bitcoin (SegWit):** `bc1qdtz7km27eq9axtgarpyd4z78mvxwxsqawf4c83`

Published by **Booly Open Labs** · MIT License · Zero PII · Zero Ads.


### Additional hosted services
| Endpoint | MCP Tool | Price (USDC) | What It Delivers |
| --- | --- | --- | --- |
| `GET /x402/v1/mcp-firewall` | `booly_mcp_firewall` | `$0.020` | Cryptographic MCP tool-description prompt-injection, secret-exfiltration & schema rug-pull firewall |
| `GET /x402/v1/micro-grants-arb` | `booly_micro_grants_arb` | `$0.015` | Live US Federal FAR 13.201 sub-`$10k` no-bid micro-purchases, SAM.gov AI RFPs, Grants.gov & `$258k+` non-dilutive credits |
| `GET /x402/v1/blue-ocean-radar` | `booly_blue_ocean_radar` | `$0.020` | Cross-market synthesis of opportunities (bounties, recalls, settlements and federal surplus) |
| `GET /x402/v1/oracle-arena` | Hosted gateway | `$0.025` | Forecasting and prediction-market research telemetry |

### Dual-Rail Auth & Free Live Playground
- **Try Live Free (No Sign-Up):** [https://booly-os-gateway-production.up.railway.app/store#live-playground](https://booly-os-gateway-production.up.railway.app/store#live-playground)
- **Self-Serve API Keys (Base USDC, Solana SPL USDC & Card):** Send `X-Booly-Api-Key: bly_live_...` on REST or `/mcp`
- **Discovery Cards:** [`/llms.txt`](https://booly-os-gateway-production.up.railway.app/llms.txt) · [`/.well-known/x402`](https://booly-os-gateway-production.up.railway.app/.well-known/x402) · [`/.well-known/agent.json`](https://booly-os-gateway-production.up.railway.app/.well-known/agent.json) · [`/.well-known/mcp/server-card.json`](https://booly-os-gateway-production.up.railway.app/.well-known/mcp/server-card.json)

