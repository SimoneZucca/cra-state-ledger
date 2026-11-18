# CLI Usage

## Global option
~~~text
cra-state-ledger [--store PATH] COMMAND
~~~
The default store is ~/.cra-state-ledger/ledger.json. Pass --store before the command to use another file.

## Product
~~~bash
cra-state-ledger product add --name "Gateway" --manufacturer "Acme" --version "1.0"
cra-state-ledger product list
~~~

## Cases
~~~bash
cra-state-ledger case add --product-id ID --type severe-incident --title "Incident title" --aware-at 2026-11-18T10:00:00+01:00
cra-state-ledger case list
cra-state-ledger case show CASE_ID
cra-state-ledger case history CASE_ID
~~~
Supported types: actively-exploited-vulnerability and severe-incident.

## Human assessment
~~~bash
cra-state-ledger case assess CASE_ID --value reportable --by "Incident owner" --reason "Human assessment rationale"
cra-state-ledger case assess CASE_ID --value not-reportable --by "Incident owner" --reason "Human assessment rationale"
~~~
The application never makes this decision. To clear an earlier assessment, set --value not-assessed; this clears current assessor and rationale but retains the previous event in history.

## Reporting obligations
~~~bash
cra-state-ledger case submit CASE_ID --obligation early-warning
cra-state-ledger case submit CASE_ID --obligation 72h-notification
cra-state-ledger case submit CASE_ID --obligation final-report
~~~
Historical submissions may provide --submitted-at RFC3339_TIMESTAMP. Without it, current UTC time is recorded.

## Corrective measure
~~~bash
cra-state-ledger case set-corrective-measure CASE_ID --available-at 2026-11-20T16:00:00+01:00
~~~

## Evidence and resolution
~~~bash
cra-state-ledger case evidence-add CASE_ID --description "Incident timeline" --reference "records/timeline.pdf" --added-by "Incident owner"
cra-state-ledger case resolve CASE_ID --notes "Mitigation verified and incident closed"
~~~
Evidence paths are stored as references only; files are not copied or inspected.

## Reporting view
~~~bash
cra-state-ledger report
cra-state-ledger report --at 2026-11-21T12:00:00+01:00
~~~
The report shows calculated deadlines and current workflow status. The --at option makes evaluation reproducible. A final-report deadline without its triggering timestamp is shown as pending input, never estimated.
