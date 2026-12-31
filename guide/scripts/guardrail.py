#!/usr/bin/env python3
"""Switch the guardrail of the MaaS gateway on or off for a model.

    python3 scripts/guardrail.py status
    python3 scripts/guardrail.py on qwen3-8-27b-int4                   # all checks
    python3 scripts/guardrail.py on qwen3-8-27b-int4 --checks prompt-injection,pii
    python3 scripts/guardrail.py off qwen3-8-27b-int4
    python3 scripts/guardrail.py off all

This is for models on your cluster. In OpenShift AI 3.6.0, external models can't have a guardrail,
and all of them return 401 while a guardrail is on for any model of the tenant.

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
WORKAROUND = "poc-guardrails-keep-provider-key"  # manifests/workarounds/guardrails-external-models.yaml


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


def check_external_models(models: list[str], accepted: bool) -> list[str]:
    """Return the external models, which can't have a guardrail in 3.6.0. Empty with the unsupported workaround."""
    external = sorted(r["metadata"]["name"] for r in listed("maasmodelrefs.maas.opendatahub.io", "-A")
                      if r["spec"]["modelRef"]["kind"] == "ExternalModel")
    filters = listed("envoyfilters.networking.istio.io", "-n", "openshift-ingress") if external else []
    if any(f["metadata"]["name"] == WORKAROUND for f in filters):
        print("Note: the workaround for external models is installed. It isn't officially supported.\n")
        return []
    if chosen := [m for m in models if m in external]:
        sys.exit(f"{', '.join(chosen)}: OpenShift AI 3.6.0 can't use guardrails with external models.")
    if external and not accepted:
        sys.exit(f"These external models return 401 while a guardrail is on: {', '.join(external)}.\n"
                 "If that is fine, run the command again with --stop-external-models.")
    return external


def switch(models: list[str], policy: str, on: bool, checks: list[str], skip: list[str]) -> None:
    current = entries()
    names = {m["name"] for _, _, m in current}
    missing = [m for m in models if m != "all" and m not in names]
    if missing:
        sys.exit(f"No subscription contains {', '.join(missing)}. Known models: {', '.join(sorted(names))}")
    changed = False
    for subscription, i, model in current:
        if "all" not in models and model["name"] not in models:
            continue
        if model["name"] in skip:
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
    parser.add_argument("--stop-external-models", action="store_true",
                        help="switch on, although all external models return 401 until you switch off again")
    parser.add_argument("--policy", default="maas-poc-guardrail", help="name of the AIGuardrail")
    args = parser.parse_args()
    if args.action == "status":
        status(args.policy)
    elif not args.models:
        parser.error("name at least one model, or `all`")
    else:
        wanted = [c.strip() for c in args.checks.split(",") if c.strip()]
        skip = []
        if args.action == "on":
            check_policy(args.policy, wanted)
            skip = check_external_models(args.models, args.stop_external_models)
        switch(args.models, args.policy, args.action == "on", wanted, skip)
