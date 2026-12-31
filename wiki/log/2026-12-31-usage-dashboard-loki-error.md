# Module 01: Loki error in the Usage dashboard, and dashboard pictures

- Changed: explanation, troubleshooting row and an unsupported workaround for the Usage dashboards in module 01, a note in module 08, and `tokens_total!="-"` in the command-line query
- Added: pictures of My Usage and Models (module 01), LLM Traffic and LLM Performance (module 02)
- Why: on 3.6.0, a request to `/v1/messages` without streaming is logged with `-` instead of a token count. One such record breaks every token panel
- Tested: single requests of each type, the Model filter, both queries, and the workaround with all filters on All
- Source: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-maas_usage_reference, and the lab cluster
- By: @erkerc, with Claude Code
