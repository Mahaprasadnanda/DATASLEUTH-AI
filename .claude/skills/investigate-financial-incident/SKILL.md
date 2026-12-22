---
name: investigate-financial-incident
description: Walk through a DATASLEUTH incident and produce an evidence-based financial data reliability assessment.
---

# Investigate a DATASLEUTH incident

1. Inspect the anomaly list and the metrics used to trigger each rule.
2. Confirm the relevant source logs and evidence catalogue entries.
3. Search historical anomaly summaries through Qdrant if configured.
4. Separate observed facts, root-cause hypotheses, and unknowns.
5. Trace affected downstream assets through lineage.
6. Check that proposed remediation covers every anomaly category.
7. Confirm validation did not modify source data.
8. Summarize the next human action and preserve the approval gate.

Do not use real customer data, execute generated SQL, or claim a root cause is confirmed without direct supporting evidence.
