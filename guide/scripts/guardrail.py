#!/usr/bin/env python3
"""Switch the guardrail of the MaaS gateway on or off for a model.

    python3 scripts/guardrail.py status
    python3 scripts/guardrail.py on glm-5-3-flash                      # all checks
    python3 scripts/guardrail.py on qwen3-8-27b-int4 --checks prompt-injection,pii
    python3 scripts/guardrail.py off glm-5-3-flash
    python3 scripts/guardrail.py off all

MODEL is the name of the MaaSModelRef, see `status`. A user can hold several subscriptions,
so the script changes every subscription that contains the model. It needs `oc`, signed in as
a user who may change MaaSSubscriptions.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

NAMESPACE = "models-as-a-service"
WORKAROUND = "manifests/12-maas-guardrails-external-models.yaml"


def oc(*args: str) -> str:
    done = subprocess.run(["oc", *args], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"oc {' '.join(args[:4])} failed: {done.stderr.strip()}")
    return done.stdout


def listed(*args: str) -> list[dict]:
    return json.loads(oc("get", *args, "-o", "json"))["items"]


def entries() -> list[tuple[str, int, dict]]:
    """(subscription, position, model entry) for every model in every subscription."""
    return [(s["metadata"]["name"], i, m)
            for s in listed("maassubscriptions.maas.opendatahub.io", "-n", NAMESPACE)
            for i, m in enumerate(s["spec"].get("modelRefs", []))]


def describe(model: dict, policy: str) -> str:
    found = [g for g in model.get("guardrails") or [] if g["ref"]["name"] == policy]
    if not found:
        return "off"
    return "on: " + (", ".join(found[0].get("checks") or []) or "all checks")


def status(policy: str) -> None:
    rows = [("MODEL", "SUBSCRIPTION", "GUARDRAIL")]
    rows += sorted((m["name"], s, describe(m, policy)) for s, _, m in entries())
    widths = [max(len(r[c]) for r in rows) for c in range(3)]
    for row in rows:
        print("   ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip())


def check_policy(policy: str, wanted: list[str]) -> None:
    item = json.loads(oc("get", "aiguardrails.aigateway.opendatahub.io", policy, "-n", NAMESPACE, "-o", "json"))
    accepted = [c for c in item.get("status", {}).get("conditions", []) if c["type"] == "Accepted"]
    if not accepted or accepted[0]["status"] != "True":
        sys.exit(f"AIGuardrail {policy} isn't accepted yet: {accepted[0]['message'] if accepted else 'no status'}")
    known = [c["name"] for c in item["spec"]["checks"]]
    unknown = [c for c in wanted if c not in known]
    if unknown:
        sys.exit(f"Unknown check: {', '.join(unknown)}. The policy has: {', '.join(known)}")


def check_external_models() -> None:
    """In 3.6.0, one guardrail breaks all external models unless the workaround is applied."""
    if not listed("externalmodels.inference.opendatahub.io", "-A"):
        return
    names = [f["metadata"]["name"] for f in listed("envoyfilters.networking.istio.io", "-n", "openshift-ingress")]
    if "poc-guardrails-keep-provider-key" not in names:
        sys.exit("This cluster has external models. In OpenShift AI 3.6.0 they return 401 as soon as a guardrail is on.\n"
                 f"Apply the workaround first: oc apply -f {WORKAROUND}")


def switch(models: list[str], policy: str, on: bool, checks: list[str]) -> None:
    current = entries()
    names = {m["name"] for _, _, m in current}
    missing = [m for m in models if m != "all" and m not in names]
    if missing:
        sys.exit(f"No subscription contains {', '.join(missing)}. Known models: {', '.join(sorted(names))}")
    changed = False
    for subscription, i, model in current:
        if "all" not in models and model["name"] not in models:
            continue
        old = model.get("guardrails") or []
        # Keep guardrails that other people attached with another policy.
        new = [g for g in old if g["ref"]["name"] != policy]
        if on:
            new.append({"ref": {"name": policy}, **({"checks": checks} if checks else {})})
        if new == old:
            continue
        path = f"/spec/modelRefs/{i}"
        patch = [{"op": "test", "path": f"{path}/name", "value": model["name"]},
                 {"op": "add", "path": f"{path}/guardrails", "value": new} if new
                 else {"op": "remove", "path": f"{path}/guardrails"}]
        oc("patch", "maassubscriptions.maas.opendatahub.io", subscription, "-n", NAMESPACE, "--type=json", "-p", json.dumps(patch))
        changed = True
    if changed:
        time.sleep(5)  # the gateway controller needs a moment before it starts the rollout
        oc("rollout", "status", "deploy/payload-processing", "-n", "openshift-ingress", "--timeout=5m")
    status(policy)
    if on and changed:
        print("\nThe first request after a start of the check server can take 25 seconds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["status", "on", "off"])
    parser.add_argument("models", nargs="*", metavar="MODEL")
    parser.add_argument("--checks", default="", help="comma-separated names, default: all checks of the policy")
    parser.add_argument("--policy", default="maas-poc-guardrail", help="name of the AIGuardrail")
    args = parser.parse_args()
    if args.action == "status":
        status(args.policy)
    elif not args.models:
        parser.error("name at least one model, or `all`")
    else:
        wanted = [c.strip() for c in args.checks.split(",") if c.strip()]
        if args.action == "on":
            check_policy(args.policy, wanted)
            check_external_models()
        switch(args.models, args.policy, args.action == "on", wanted)
