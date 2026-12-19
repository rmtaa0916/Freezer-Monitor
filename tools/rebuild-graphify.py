#!/usr/bin/env python3
"""Build a Graphify index from committed application code only."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = "0.9.131"
PREFIXES = ("webapp/coldwatch/", "cloud/", "tests/")
SUFFIXES = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".gs", ".py", ".html"}

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)

def clean(value, prefix):
    if isinstance(value, str):
        return value.replace(prefix + "/", "").replace(prefix, ".").replace(".gs.js", ".gs").replace(".html.inline.js", ".html")
    if isinstance(value, list):
        return [clean(item, prefix) for item in value]
    if isinstance(value, dict):
        return {clean(k, prefix): clean(v, prefix) for k, v in value.items()}
    return value

def main():
    cli = shutil.which("graphify")
    if not cli:
        raise SystemExit("Install graphifyy==" + PIN + " locally first.")
    revision = git("rev-parse", "HEAD").decode().strip()
    rows = git("ls-tree", "-rz", "HEAD").split(b"\0")
    files = []
    for row in rows:
        if not row:
            continue
        metadata, name = row.decode().split("\t", 1)
        mode = metadata.split()[0]
        p = PurePosixPath(name)
        root_script = len(p.parts) == 1 and name.startswith("freezer_") and p.suffix in (".gs", ".js")
        if not (name.startswith(PREFIXES) or root_script) or p.suffix not in SUFFIXES:
            continue
        if mode not in ("100644", "100755") or any(x.startswith(".") for x in p.parts):
            raise SystemExit("Unexpected source entry: " + name)
        files.append(name)
    if not files:
        raise SystemExit("No eligible source files.")
    included = []
    digest = hashlib.sha256()  # source provenance, not a security decision
    with tempfile.TemporaryDirectory(prefix="coldwatch-graphify-") as raw:
        base = Path(raw)
        corpus, home = base / "corpus", base / "home"
        corpus.mkdir()
        home.mkdir()
        for name in sorted(files):
            data = git("show", "HEAD:" + name)
            digest.update(name.encode() + b"\0" + data + b"\0")
            src = corpus / name
            if src.suffix == ".gs":
                src = src.with_suffix(".gs.js")
            src.parent.mkdir(parents=True, exist_ok=True)
            if src.suffix == ".html":
                html = data.decode("utf-8-sig")
                pieces = re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", html, re.I | re.S)
                chunks, line = [], 0
                for m in pieces:
                    if re.search(r"\bsrc\s*=|\bapplication/(?:json|ld\+json)", m.group(1), re.I):
                        continue
                    at = html.count("\n", 0, m.start(2))
                    chunks.append("\n" * max(0, at - line))
                    code = re.sub(r"<\?[\s\S]*?\?>", lambda x: "null" + "\n" * x[0].count("\n"), m.group(2))
                    chunks.append(code)
                    line = at + code.count("\n")
                if not chunks or not "".join(chunks).strip():
                    continue
                data = "".join(chunks).encode()
                src = src.with_suffix(".html.inline.js")
            if src.exists():
                raise SystemExit("Duplicate staged path")
            src.write_bytes(data)
            included.append(name)
        env = {
            "HOME": str(home),
            "PATH": os.defpath,
            "GRAPHIFY_BACKEND": "none",
            "GRAPHIFY_QUERY_LOG_DISABLE": "1",
            "PYTHONHASHSEED": "0",
        }
        subprocess.run([cli, "extract", ".", "--code-only", "--no-viz"], cwd=corpus, env=env, check=True)
        raw_graph = json.loads((corpus / "graphify-out/graph.json").read_text())
        graph = clean(raw_graph, str(corpus))
        graph = clean(graph, str(base))
    nodes = graph.get("nodes", [])
    links = graph.get("links", graph.get("edges", []))
    if len(nodes) < 20 or not links:
        raise SystemExit("Unexpectedly empty graph")
    info = graph.get("graph", {})
    version = info.get("graphify_version")
    if version and version != PIN:
        raise SystemExit("Wrong Graphify version: " + str(version))
    rendered = json.dumps(graph, ensure_ascii=False, separators=(",", ":")) + "\n"
    private = re.search(
        r"(?:[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|(?!x)x|"
        r"https?://|(?:192\.168|169\.254)\.[0-9]+\.[0-9]+|"
        r"/(?:root|home|tmp|sdcard)/|[A-Za-z]:\\\\Users\\\\|"
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
        r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|ya29\.[A-Za-z0-9_-]+|TBHIV[_-]\d{3}\b))",
        rendered, re.I
    )
    if private:
        raise SystemExit("Graph contains a private identifier or local path; not writing")
    out = ROOT / "graphify-out"
    out.mkdir(exist_ok=True)
    (out / "graph.json").write_text(rendered)
    files = included
    by_area = {p: sum(n.startswith(p) for n in files) for p in PREFIXES}
    by_area["Root freezer scripts"] = sum("/" not in n for n in files)
    report = [
        "# Coldwatch / Freezer Monitoring code map", "",
        f"Source revision: {revision}",
        f"Source inventory SHA-256: {digest.hexdigest()}",
        f"Extractor: Graphify {PIN}; local AST only, no model backend.", "",
        f"{len(files)} tracked files, {len(nodes)} nodes, {len(links)} edges.", "",
        "## Coverage", "",
        *(f"- {p}: {count} files" for p, count in by_area.items()),
        "",
        "This maps the public repository code; it does not claim exact parity with the live app.",
        "It does not index live Apps Script projects, cameras, footage, Sheets or sensor readings,",
        "credentials, operational receipts, experiments or runtime configuration files.",
        "Static edges can miss Apps Script globals, template dispatch, and dynamic calls.",
        "Check the source and the actual deployed revision before making changes.",
        "",
        "## Start here", "",
        "- Apps Script web entry: explain doGet and verify the source path.",
        "- Scheduled refresh and alerts: query freezerScheduledTrialTick.",
        "- Cloud capture and dashboard: trace the checked-in module boundary.",
        "- Use the matching Git revision; rebuild after the tracked source changes.",
        "",
    ]
    (out / "GRAPH_REPORT.md").write_text("\n".join(report))
    print(f"GRAPH_VERIFIED files={len(files)} nodes={len(nodes)} edges={len(links)}")

if __name__ == "__main__":
    main()
