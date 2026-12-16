#!/usr/bin/env python3
"""Compare two tenant inventories and print a migration checklist.

Usage: compare.py <source-inventory-dir> <target-inventory-dir> [--out checklist.md]

The source is the tenant you leave. The target is the tenant you move to.
Both directories come from scripts/inventory.sh. Standard library only.
"""

import argparse
import json
import os
import sys
from pathlib import Path

# File name, title, function that gives the match key for one record.
SIMPLE = [
    ("container-registries", "Container registry integrations", lambda r: (r["type"], r.get("registryDomain") or r["name"])),
    ("code-repositories", "Code repositories scanned", lambda r: (r.get("provider"), r["repository"])),
    ("alert-channels", "Alert channels", lambda r: (r["type"], r["name"])),
    ("alert-rules", "Alert rules", lambda r: r["name"]),
    ("report-rules", "Report rules", lambda r: r["name"]),
    ("resource-groups", "Resource groups", lambda r: (r["type"], r["name"])),
    ("team-users", "Users", lambda r: (r.get("email") or "").lower()),
    ("agent-tokens", "Agent access tokens (by alias)", lambda r: r["tokenAlias"]),
    ("vulnerability-exceptions", "Vulnerability exceptions", lambda r: r["exceptionName"]),
    ("alert-profiles-custom", "Custom alert profiles", lambda r: r["alertProfileId"]),
    ("policies-custom", "Custom policies", lambda r: r.get("title") or r["policyId"]),
    ("queries-custom", "Custom queries", lambda r: r["queryId"]),
]


def load(directory, name):
    path = Path(directory) / f"{name}.json"
    if not path.exists():
        return []
    with path.open() as f:
        return json.load(f)


def is_empty(directory):
    """True when every inventory file in the directory is missing or empty."""
    names = ["cloud-accounts", "agents", "policies-state", "team-users"] + [n for n, _, _ in SIMPLE]
    return all(not load(directory, n) for n in names)


def fmt_key(key):
    if isinstance(key, tuple):
        return " / ".join(str(k) for k in key)
    return str(key)


def missing(source, target, keyfn):
    have = {keyfn(r) for r in target}
    return [r for r in source if keyfn(r) not in have]


def cloud_section(src, tgt):
    """Cloud integrations, matched on type and cloud account."""
    lines = ["## Cloud integrations", ""]
    keyfn = lambda r: (r["type"], r.get("account"))
    todo = missing(src, tgt, keyfn)
    have = {keyfn(r) for r in tgt}
    done = [r for r in src if keyfn(r) in have]
    if not src:
        lines.append("The source tenant has no cloud integrations.")
    for r in todo:
        lines.append(f"- [ ] {r['type']} for {r.get('account') or r['name']} (source name: {r['name']})")
    for r in done:
        lines.append(f"- [x] {r['type']} for {r.get('account') or r['name']}")
    unhealthy = [r for r in tgt if r.get("enabled") and r.get("ok") is False]
    if unhealthy:
        lines += ["", "Target integrations that report an error:"]
        lines += [f"- {r['type']} {r.get('account')} ({r['name']})" for r in unhealthy]
    return lines, len(todo)


def policy_state_section(src, tgt):
    """Built-in policies whose enabled, alert or severity setting differs."""
    lines = ["## Built-in policy settings that differ", ""]
    t = {r["policyId"]: r for r in tgt if r.get("owner") == "Lacework"}
    diffs = []
    for r in src:
        if r.get("owner") != "Lacework" or r["policyId"] not in t:
            continue
        o = t[r["policyId"]]
        changed = [f for f in ("enabled", "alertEnabled", "severity") if r.get(f) != o.get(f)]
        if changed:
            detail = ", ".join(f"{f}: {o.get(f)} -> {r.get(f)}" for f in changed)
            diffs.append(f"- [ ] {r['policyId']}: {detail}")
    lines += diffs or ["No differences."]
    return lines, len(diffs)


def agents_section(src, tgt):
    lines = ["## Agents", ""]
    lines.append(f"Source: {len(src)} agents. Target: {len(tgt)} agents.")
    src_hosts = {a["hostname"] for a in src}
    tgt_hosts = {a["hostname"] for a in tgt}
    moved = len(src_hosts & tgt_hosts)
    lines.append(f"Hostnames seen in both tenants: {moved}.")
    lines.append("Containers and autoscaled hosts change hostname, so count by service or cluster too.")
    return lines, max(len(src_hosts - tgt_hosts), 0)


def build(source_dir, target_dir):
    out = ["# Migration checklist", "",
           f"Source: `{source_dir}`. Target: `{target_dir}`.",
           "A ticked item exists in the target. An open item is still to do.", ""]
    total = 0

    lines, n = cloud_section(load(source_dir, "cloud-accounts"), load(target_dir, "cloud-accounts"))
    out += lines + [""]
    total += n

    for name, title, keyfn in SIMPLE:
        src, tgt = load(source_dir, name), load(target_dir, name)
        todo = missing(src, tgt, keyfn)
        total += len(todo)
        out += [f"## {title}", ""]
        if not src:
            out += ["None in the source tenant.", ""]
            continue
        out += [f"- [ ] {fmt_key(keyfn(r))}" for r in todo]
        if not todo:
            out.append(f"All {len(src)} present in the target.")
        out.append("")

    lines, n = policy_state_section(load(source_dir, "policies-state"), load(target_dir, "policies-state"))
    out += lines + [""]
    total += n

    lines, _ = agents_section(load(source_dir, "agents"), load(target_dir, "agents"))
    out += lines + [""]

    out += ["## Not covered by this check", "",
            "- Policy exceptions. Read them per policy.",
            "- Alert channel settings, such as SIEM endpoints and keys. Only the type and name are compared.",
            "- SSO and SAML settings, user groups and roles.",
            "- History: alerts, compliance reports and vulnerability results stay in the source tenant.", ""]
    out.insert(4, f"Open items: {total}.")
    return "\n".join(out), total


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source")
    p.add_argument("target")
    p.add_argument("--out", help="write the checklist to this file")
    args = p.parse_args(argv)
    for d in (args.source, args.target):
        if not Path(d).is_dir():
            p.error(f"not a directory: {d}")
    if is_empty(args.source):
        p.error(f"the source inventory is empty: {args.source}. Run inventory.sh again and check for errors.")
    text, _ = build(args.source, args.target)
    if args.out:
        # The checklist holds account IDs and email addresses.
        fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
