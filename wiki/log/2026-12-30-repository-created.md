# Repository created

- Imported the OpenShift AI PoC super guide in its deck style: hub, modules 00 to 08, G0, manifests, scripts and the GitOps folder. Commands and manifests are unchanged, except for file paths and the repository URL.
- Split it into one folder per module. The registry, menus and hub cards are now generated from each `module.json`.
- Added module 09, GPU sharing. Changed against its source document: menu path and field names of hardware profiles in 3.6, minimum OpenShift version 4.20, the restriction for projects that Kueue manages, and a GPU Operator 26.7.1 known issue.
- Added module 10, the Navigator demo. Event details and lab hostnames were removed; the connection to a shared model was rewritten for any OpenAI-compatible endpoint.
- Copied the wiki pages and cited snapshots that the guide was built from. Selection rules are in [provenance](../../raw/README.md).
- Every earlier verification result was kept as evidence, but all imported modules start as `needs-review`.
- Sources: the repository's own wiki, and docs.redhat.com pages for OpenShift AI 3.6 read on 2026-12-30.
