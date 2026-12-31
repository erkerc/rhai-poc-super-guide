# Module 01: Loki error in the Usage dashboard

- Changed: new section and troubleshooting row in module 01, a note in module 08, and `tokens_total!="-"` in the command-line query
- Why: on 3.6.0, a request to `/v1/messages` without streaming is logged with `-` instead of a token count. One such record breaks every token panel
- Tested: single requests of each type, the Model filter in the browser, and both queries. Nothing on the cluster was changed
- Source: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-maas_usage_reference, and the lab cluster
- By: @erkerc, with Claude Code
