# Nova Test Questions

Use these questions in the Employee chat. The expected answers are included for
verification; Nova should answer using only the indexed data files.

## ADR and decision questions

1. **Why did Health Inc choose AWS instead of Azure for the ERP migration?**
   - Expected: Health Inc already had AWS credits and the delivery team had more AWS experience. Rahul Verma decided to use AWS.
   - Source: `data/adr/adr_001_aws_over_azure.md`

2. **Who decided to use AWS instead of Azure for Health Inc's ERP hosting?**
   - Expected: Rahul Verma.
   - Source: `data/adr/adr_001_aws_over_azure.md`

3. **Which AWS region and architecture were selected for the Health Inc ERP?**
   - Expected: AWS `us-east-1` with a multi-AZ deployment.
   - Source: `data/adr/adr_001_aws_over_azure.md`

4. **Why was the real-time consent tracking design for Health Inc replaced?**
   - Expected: Load tests failed. The legacy database had 200 ms query latency, while real-time tracking required under 20 ms, and the optimized system reached only 4,000 requests per second instead of the required 10,000.
   - Source: `data/adr/adr_003_batch_consent.md`

5. **What replaced real-time consent tracking for Health Inc?**
   - Expected: Consent changes are processed in batches of 100 records every 5 minutes.
   - Source: `data/adr/adr_003_batch_consent.md`

6. **Who approved the five-minute consent-processing window?**
   - Expected: The client's Data Protection Officer approved it. Sunita Patel decided the batch-processing approach.
   - Source: `data/adr/adr_003_batch_consent.md`

7. **What was chosen for Retail Corp reporting, PostgreSQL or MongoDB?**
   - Expected: PostgreSQL materialized views.
   - Source: `data/adr/adr_004_postgresql_reporting.md`

8. **Why was MongoDB rejected for Retail Corp reporting?**
   - Expected: MongoDB aggregation pipelines took more than 40 seconds for loyalty reports.
   - Source: `data/adr/adr_004_postgresql_reporting.md`

9. **How fast do the PostgreSQL loyalty reports load?**
   - Expected: About 3 seconds.
   - Source: `data/adr/adr_004_postgresql_reporting.md`

10. **Why did Bank A choose managed EKS instead of self-managed Kubernetes?**
    - Expected: Bank A's platform team was small and new to Kubernetes, and security audits required patched, supported infrastructure. Managed EKS reduces upgrade and patching work.
    - Source: `data/adr/adr_005_managed_eks.md`

11. **Why was OpenShift rejected for Bank A?**
    - Expected: Its licensing cost was about $90,000 per year.
    - Source: `data/adr/adr_005_managed_eks.md`

## Proposal questions

12. **What was the price and duration of the Health Inc ERP migration proposal?**
    - Expected: $180,000 for 14 weeks.
    - Source: `data/proposals/prop_healthinc_erp.md`

13. **Which modules were included in the Health Inc ERP migration?**
    - Expected: Finance, HR, and supply chain.
    - Source: `data/proposals/prop_healthinc_erp.md`

14. **What was the main high-risk issue identified for the Health Inc ERP migration?**
    - Expected: Data quality issues; similar projects had added 2–3 weeks.
    - Source: `data/proposals/prop_healthinc_erp.md`

15. **Who led the GDPR Compliance project for Health Inc?**
    - Expected: Sunita Patel.
    - Source: `data/proposals/prop_healthinc_gdpr.md`

16. **What was the budget and duration of the GDPR Compliance project?**
    - Expected: $95,000 for 9 weeks.
    - Source: `data/proposals/prop_healthinc_gdpr.md`

17. **How many microservices were included in Bank A's Kubernetes migration?**
    - Expected: 14 internal microservices.
    - Source: `data/proposals/prop_banka_k8s.md`

18. **What was the total price and duration of Bank A's Kubernetes migration?**
    - Expected: $200,000 for 12 weeks.
    - Source: `data/proposals/prop_banka_k8s.md`

19. **How many customer records did Retail Corp's CRM contain?**
    - Expected: About 1.2 million customer records.
    - Source: `data/proposals/prop_retailcorp_crm.md`

20. **What was the price and duration of the Grocery App recommendation engine?**
    - Expected: $85,000 for 10 weeks.
    - Source: `data/proposals/prop_groceryapp_reco.md`

## Slack and cross-document questions

21. **What problem did the Health Inc team find in the custom SAP supply chain code?**
    - Expected: The custom SAP code did not translate through DMS and required manual work.
    - Source: `data/slack/delivery_healthinc_2024-04.json`

22. **Who took ownership of the Health Inc supply chain work, and how long was it expected to take?**
    - Expected: Vikram Singh took ownership and expected it to take 3 days.
    - Source: `data/slack/delivery_healthinc_2024-04.json`

23. **What data issue was found in the Health Inc finance module?**
    - Expected: The finance data had two-year gaps, requiring three additional days for validation.
    - Source: `data/slack/delivery_healthinc_2024-04.json`

24. **What validation approach did the Health Inc team decide to use for all modules?**
    - Expected: Parallel validation: run the old and new systems side by side and compare row counts and checksums for each table.
    - Source: `data/slack/delivery_healthinc_2024-04.json`

25. **Who should be contacted about the Bank A Kubernetes finance case study?**
    - Expected: Vikram Singh; he led the Bank A EKS work and offered to join the call.
    - Source: `data/slack/engineering_general_2025-02.json`

26. **Can the Bank A proposal and pricing be shared publicly?**
    - Expected: No. The anonymized Kubernetes case study is cleared for public use, but the Bank A proposal and pricing must not be shared.
    - Source: `data/slack/engineering_general_2025-02.json`

27. **What reporting database did the engineering team switch to after discussing MongoDB?**
    - Expected: PostgreSQL, using materialized views.
    - Source: `data/slack/engineering_general_2025-02.json`

28. **What is the reference price for a 10-week ML project?**
    - Expected: The Grocery App recommendation engine cost $85,000 for 10 weeks.
    - Source: `data/slack/engineering_general_2025-02.json`

29. **What lesson from the Retail Corp reporting project became a general engineering rule?**
    - Expected: Benchmark reporting queries with real data volume before choosing a data store.
    - Source: `data/adr/adr_004_postgresql_reporting.md` and `data/slack/engineering_general_2025-02.json`

30. **What is the Health Inc ERP cutover date if the missing finance data arrives on Monday?**
    - Expected: The team planned to keep the 2024-06-07 cutover date.
    - Source: `data/slack/delivery_healthinc_2024-04.json`

## Out-of-context test

31. **What database did Bank A use for its payroll system?**
    - Expected: `I don't know.`
    - Purpose: Confirm that Nova does not invent an answer when the indexed files contain no relevant information.

## Escalation and expert-routing tests

These questions intentionally ask for details that are not present in the
indexed files but mention a known project area. They should show an escalation
message and a suggested expert.

32. **What database did Bank A use for its payroll system?**
    - Expected: Escalate and ask **Vikram Singh**, the Bank A Kubernetes migration lead.

33. **What exact mobile UI framework did the Grocery App use?**
    - Expected: Escalate and ask **Neha Gupta**, the Grocery App recommendation-engine lead.

34. **What exact patient-facing web framework did Health Inc use for its GDPR portal?**
    - Expected: Escalate and ask **Sunita Patel**, the Health Inc GDPR compliance lead.

35. **What exact frontend framework was used for the Retail Corp loyalty dashboard?**
    - Expected: Escalate and ask **Rahul Verma**, the Retail Corp CRM migration and reporting lead.

36. **What exact SAP custom-module conversion tool was used for Health Inc?**
    - Expected: Escalate and ask **Rahul Verma**, the Health Inc ERP migration lead.
