---
name: financial-incident-investigation
description: Investigate a synthetic financial data incident using DATASLEUTH's anomaly signals, Qdrant memory, lineage, evidence catalogue, and safe remediation review.
---

# Financial incident investigation

Use this skill when asked to investigate an incident, explain a detected anomaly, or improve DATASLEUTH's investigation behavior.

## Procedure
1. Load the incident and inspect its typed anomaly records. Treat detector outputs as observations, not causes.
2. Search Qdrant for similar historical anomaly summaries. Do not retrieve or index raw financial rows.
3. Build an evidence catalogue with stable references for anomaly metrics and relevant pipeline-log messages.
4. Use the PydanticAI investigator's read-only tools to inspect exact evidence references and similar findings.
5. Produce at most three root-cause hypotheses. Each hypothesis must cite one or more evidence references and list unknowns.
6. Traverse data lineage from affected source assets. Distinguish direct assets from downstream assets.
7. Generate remediation actions that cover the detected anomaly categories. Do not execute SQL.
8. Run the read-only validator and the plan-coverage critic.
9. Record the execution trace, degraded-service status, and human-review requirement.

## Guardrails
- Never infer or expose customer identity, account details, payment details, or loan-holder details.
- Never fill missing financial amounts with guessed values.
- Negative amounts may be reversals; request business-rule confirmation.
- Never execute generated SQL, perform production writes, or self-approve an action.
- Reject every model-suggested evidence reference that is absent from the current evidence catalogue.

## Completion checklist
- [ ] Every hypothesis is evidence-backed and marked as a hypothesis.
- [ ] Missing evidence and follow-up checks are explicit.
- [ ] Downstream impact is traceable to a source asset.
- [ ] Remediation coverage is reviewed.
- [ ] Validation is read-only.
- [ ] Human approval remains required.
