#!/usr/bin/env python3
"""Keyless, two-provider loopback checks for a trusted ORCHNES CLI binary."""
import argparse
import hashlib
import http.server
import json
import math
import platform
import re
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time

PROMPT = "synthetic-secret-prompt"
ANSWER = "fixture answer"
OK = {"choices":[{"message":{"content":ANSWER},"finish_reason":"stop"}],
      "usage":{"prompt_tokens":3,"completion_tokens":2}}
CASES = {
    "success": (True, "", [1,0]),
    "fallback-control": (True, "", [1,1]),
    "retry-control": (True, "", [2,0]),
    "malformed": (False, "uncertain outcome", [1,0]),
    "empty": (False, "uncertain outcome", [1,0]),
    "truncated": (False, "uncertain outcome", [1,0]),
    "disconnect": (False, "uncertain outcome", [1,0]),
    "refusal": (False, "stopped on refusal or content filter", [1,0]),
    "content-filter": (False, "stopped on refusal or content filter", [1,0]),
    "slow": (False, "uncertain outcome", [1,0]),
    "retry-after-budget": (False, "retry budget exhausted", [1,0]),
    "connect-refused": (True, "", [0,1]),
    "max-attempts": (False, "retry budget exhausted", [1,0]),
    "unpriced": (True, "", [1,0]),
    "missing-usage": (True, "", [1,0]),
    "partial-usage": (True, "", [1,0]),
}

def evaluate(case, returncode, stdout, stderr, counts, seconds, protocol_errors):
    if case not in CASES:
        raise ValueError(f"Unknown case: {case}")
    success, diagnostic, expected_counts = CASES[case]
    errors = []
    if (returncode == 0) != success:
        errors.append("unexpected exit status")
    if stdout.strip() != (ANSWER if success else ""):
        errors.append("unexpected stdout")
    if diagnostic and diagnostic not in stderr.lower():
        errors.append("wrong failure classification")
    if list(counts) != expected_counts:
        errors.append("unexpected primary/backup request counts")
    if case == "slow" and seconds >= 3:
        errors.append("deadline exceeded three-second observation bound")
    if PROMPT in stderr or PROMPT in stdout:
        errors.append("synthetic prompt leaked into diagnostics")
    if protocol_errors:
        errors.append("invalid wire request observed")
    return errors

# Made-up USD prices per million tokens; never a provider price sheet. A successful
# fixture completion is 3 input + 2 output tokens; failed attempts have no usage data.
PRICES = {"primary": (2, 4), "backup": (1, 3)}
COMPLETION_LINE = re.compile(
    r"model=(primary|backup) tier=(T1|T2) tokens in=(\d+) out=(\d+) (\$\d+\.\d{6}|cost n/a)"
)

def completion_receipt(case, stderr, counts):
    """Validate reported model/usage/cost against known fixture data, not real billing."""
    success, _, expected_counts = CASES[case]
    receipt = {
        "model": None, "fixture_input_tokens": None, "fixture_output_tokens": None,
        "estimated_success_cost_usd": None, "actual_provider_cost_usd": None,
    }
    if not success:
        return receipt, []
    matches = [COMPLETION_LINE.fullmatch(line) for line in stderr.splitlines()]
    matches = [match for match in matches if match is not None]
    if len(matches) != 1:
        return receipt, ["missing or duplicate completion metrics"]
    model, tier, input_tokens, output_tokens, cost = matches[0].groups()
    expected_model = "backup" if expected_counts[1] else "primary"
    expected_tier = "T1" if expected_model == "backup" else "T2"
    if model != expected_model or tier != expected_tier or list(counts) != expected_counts:
        return receipt, ["completion metrics do not match observed endpoint/route"]
    receipt["model"] = model
    if case not in ("missing-usage", "partial-usage"):
        expected_usage = (OK["usage"]["prompt_tokens"], OK["usage"]["completion_tokens"])
        if (int(input_tokens), int(output_tokens)) != expected_usage:
            return receipt, ["completion metrics do not match fixture token counters"]
        receipt["fixture_input_tokens"], receipt["fixture_output_tokens"] = expected_usage
    elif case == "partial-usage":
        expected_input = OK["usage"]["prompt_tokens"]
        if int(input_tokens) != expected_input:
            return receipt, ["completion metrics do not match known fixture input counter"]
        receipt["fixture_input_tokens"] = expected_input
    if case in ("unpriced", "missing-usage", "partial-usage"):
        if cost != "cost n/a":
            return receipt, ["unknown usage or unpriced completion must not be estimated"]
    else:
        price_in, price_out = PRICES[model]
        micros = expected_usage[0] * price_in + expected_usage[1] * price_out
        estimate = f"{micros // 1_000_000}.{micros % 1_000_000:06d}"
        if cost != f"${estimate}":
            return receipt, ["completion cost does not match synthetic price and usage"]
        receipt["estimated_success_cost_usd"] = estimate
    return receipt, []

def summarize(results):
    """Nearest-rank quantiles include every measured result, including failures."""
    grouped = {}
    for row in results:
        grouped.setdefault(row["case"], []).append(row)
    summary = {}
    for case, rows in grouped.items():
        times = sorted(row["elapsed_seconds"] for row in rows if "elapsed_seconds" in row)
        def quantile(q):
            return times[math.ceil(len(times) * q) - 1] if times else None
        summary[case] = {
            "samples": len(rows),
            "passed": sum(row["status"] == "pass" for row in rows),
            "failed": sum(row["status"] == "fail" for row in rows),
            "not_verified": sum(row["status"] == "not-verified" for row in rows),
            "timed_samples": len(times),
            "p50_seconds": quantile(.50),
            "p95_seconds": quantile(.95),
            "max_seconds": quantile(1),
        }
    return summary

class Provider(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, case):
        super().__init__(("127.0.0.1",0), Handler)
        self.case = case
        self.count = 0
        self.errors = []
        self.lock = threading.Lock()

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self,*args):
        pass
    def do_POST(self):
        s = self.server
        with s.lock:
            s.count += 1
            ordinal = s.count
        self.connection.settimeout(3)
        try:
            n = int(self.headers.get("Content-Length","0"))
            if not 0 < n <= 65536:
                raise ValueError("bad length")
            body = json.loads(self.rfile.read(n))
            if (self.path != "/v1/chat/completions" or self.headers.get("Authorization")
                or body["messages"][-1]["content"] != PROMPT):
                raise ValueError("unexpected path, auth or prompt")
        except (ValueError, KeyError, IndexError, TypeError, OSError):
            with s.lock:
                s.errors.append("invalid synthetic request")
            self.send_error(400)
            return
        case = s.case
        response = OK
        status = 200
        retry_after = None
        if case == "disconnect":
            self.close_connection = True
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            return
        if case == "slow":
            time.sleep(4)
        if case == "malformed":
            raw = ("not-json "+PROMPT).encode()
        elif case == "empty":
            raw = b""
        elif case == "truncated":
            # A valid HTTP 200 header with an intentionally incomplete body.
            raw = b'{"choices":['
        else:
            if case == "refusal":
                response = {"choices":[{"message":{"content":None,"refusal":"refused "+PROMPT},"finish_reason":"stop"}]}
            elif case == "content-filter":
                response = {"choices":[{"message":{"content":None},"finish_reason":"content_filter"}]}
            elif case == "fallback-control":
                status = 401
                response = {"error":{"type":"authentication_error","message":"synthetic authentication failure"}}
            elif case in ("retry-control", "max-attempts") and ordinal == 1:
                status = 429
                retry_after = "0"
                response = {"error":{"type":"rate_limit_error","message":"synthetic rate limit"}}
            elif case == "retry-after-budget":
                status = 429
                retry_after = "60"
                response = {"error":{"type":"rate_limit_error","message":"synthetic rate limit"}}
            if case == "missing-usage":
                response = {key: value for key, value in OK.items() if key != "usage"}
            if case == "partial-usage":
                response = {**OK, "usage": {"prompt_tokens": 3}}
            raw = json.dumps(response).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(raw)+(20 if case=="truncated" else 0)))
            if retry_after:
                self.send_header("Retry-After",retry_after)
            self.end_headers()
            self.wfile.write(raw)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            # Expected in timeout and disconnect cases; the request was counted.
            pass

def run_case(binary, case):
    servers, threads = [], []
    refused_socket = None
    with tempfile.TemporaryDirectory(prefix="orchnes-gateway-lab-") as temp:
        root = Path(temp)
        try:
            # Hold a bound but non-listening socket to avoid reusing a closed ephemeral port.
            if case == "connect-refused":
                refused_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                refused_socket.bind(("127.0.0.1", 0))
            for mode in (("success",) if refused_socket else (case, "success")):
                server = Provider(mode)
                servers.append(server)
                t = threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.05},daemon=True)
                threads.append(t)
                t.start()
            cfg = root / "synthetic.yaml"
            max_elapsed = 1 if case in ("slow","retry-after-budget") else 5
            ports = [server.server_address[1] for server in servers]
            if refused_socket:
                ports.insert(0, refused_socket.getsockname()[1])
            max_attempts = 1 if case == "max-attempts" else 4
            rows = []
            for i, port in enumerate(ports):
                name = "primary" if i == 0 else "backup"
                tier = "T2" if i == 0 else "T1"
                price_in, price_out = PRICES[name]
                prices = "" if case == "unpriced" else f"    price_in: {price_in}\n    price_out: {price_out}\n"
                rows.append(
                    f"  - id: {name}\n    provider: openai\n    base_url: http://127.0.0.1:{port}/v1\n"
                    f"    model: synthetic-{i}\n    tier: {tier}\n    local: true\n" + prices
                )
            cfg.write_text(
                f"timeout_secs: 10\nmax_attempts: {max_attempts}\nmax_elapsed_secs: {max_elapsed}\n"
                "retries: 2\nretry_ambiguous: false\nmodels:\n" + "".join(rows), encoding="utf-8"
            )
            home = root / "home"
            home.mkdir()
            # Do not inherit keys, proxy settings, cloud or project configuration.
            env = {"PATH":os.defpath,"HOME":str(home),"USERPROFILE":str(home),
                   "TMP":temp,"TEMP":temp,"TMPDIR":temp,"LANG":"C.UTF-8",
                   "NO_PROXY":"127.0.0.1,localhost"}
            if os.name == "nt" and "SystemRoot" in os.environ:
                env["SystemRoot"] = os.environ["SystemRoot"]
            started = time.monotonic()
            proc = subprocess.run([str(binary),"ask","--config",str(cfg),"--tier","T2",PROMPT],
                                  cwd=root,env=env,text=True,encoding="utf-8",errors="replace",
                                  capture_output=True,timeout=12)
            seconds = time.monotonic()-started
            # Process exited; allow a bounded interval to observe a late local request.
            time.sleep(0.075)
            counts = [server.count for server in servers]
            if refused_socket:
                counts.insert(0, 0)
            wire_errors = [e for server in servers for e in server.errors]
            failures = evaluate(case,proc.returncode,proc.stdout,proc.stderr,counts,seconds,wire_errors)
            completion, receipt_errors = completion_receipt(case, proc.stderr, counts)
            failures.extend(receipt_errors)
            return {"case":case,"status":"pass" if not failures else "fail",
                    "exit_code":proc.returncode,"request_counts":counts,
                    "elapsed_seconds":round(seconds,6),"completion":completion,"failures":failures}
        finally:
            if refused_socket:
                refused_socket.close()
            for s in servers:
                s.shutdown()
                s.server_close()
            for t in threads:
                t.join(timeout=1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",required=True,type=Path,help="Trusted, explicitly selected ORCHNES CLI executable")
    parser.add_argument("--sha256",help="Expected SHA-256 (recommended for released binaries)")
    parser.add_argument("--case",choices=tuple(CASES),action="append",help="Repeat to run specific cases; default all")
    parser.add_argument("--repeat",type=int,default=1,help="Run each selected case 1–20 times")
    args = parser.parse_args()
    if not 1 <= args.repeat <= 20:
        parser.error("repeat must be between 1 and 20")
    binary = args.binary.resolve(strict=True)
    if not binary.is_file():
        parser.error("binary must resolve to a file")
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    if args.sha256 and digest != args.sha256.lower():
        parser.error("binary SHA-256 mismatch")
    if args.case and len(set(args.case)) != len(args.case):
        parser.error("duplicate case")
    results = []
    for trial in range(1, args.repeat + 1):
        for case in args.case or CASES:
            try:
                row = run_case(binary,case)
            except (OSError,subprocess.TimeoutExpired) as exc:
                row = {"case":case,"status":"not-verified","failures":[type(exc).__name__]}
            row["trial"] = trial
            results.append(row)
    report = {
        "schema_version": 2, "scope": "synthetic loopback HTTP only",
        "model_quality": "not-evaluated", "actual_provider_cost_usd": None,
        "binary_sha256": digest, "repeat": args.repeat,
        "environment": {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version()},
        "synthetic_prices_usd_per_million": PRICES,
        "summary": summarize(results), "results": results,
    }
    print(json.dumps(report,indent=2))
    return 0 if all(x["status"]=="pass" for x in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
