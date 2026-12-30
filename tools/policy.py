"""Content that must never reach this repository or its board. See wiki/pages/content-rules.md."""
from __future__ import annotations

import re

SECRETS = {
    "private key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "OpenShift token": r"\bsha256~[A-Za-z0-9_-]{30,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "OpenAI or Anthropic key": r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}",
    "Hugging Face token": r"\bhf_[A-Za-z0-9]{30,}",
    "NVIDIA API key": r"\bnvapi-[A-Za-z0-9_-]{30,}",
    "signed JWT": r"\beyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}",
    "MaaS key": r"\bsk-oai-[A-Za-z0-9_-]{16,}",
}
EXAMPLES = ("sk-oai-9876543210abcdef", "sk-maas-REPLACE_WITH_YOUR_MAAS_KEY")  # made-up values
HOST = re.compile(r"\b(?:api|apps)\.((?:[a-z0-9-]+\.)+[a-z]{2,})\b")
SAFE_HOST = re.compile(
    r"(?:^|\.)(?:example\.(?:com|org|net)|redhat\.com|openshift\.io|openshift\.com|k8s\.io|github\.com|openai\.com|anthropic\.com|"
    r"githubcopilot\.com|toystore\.com|externalhostname\.com|abc\.p1\.openshiftapps\.com|local)$")
assert not SAFE_HOST.search(HOST.findall("api.lab.acme-corp.io")[0]), "the hostname rule is broken"


def violations(text: str, hosts: bool = True) -> list[str]:
    for example in EXAMPLES:
        text = text.replace(example, "")
    found = [f"looks like a {label}" for label, pattern in SECRETS.items() if re.search(pattern, text)]
    if hosts:
        found += [f"real-looking cluster host '{h}'. Use example.com" for h in sorted(set(HOST.findall(text))) if not SAFE_HOST.search(h)]
    return found
