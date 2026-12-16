# Repo guidance

## What this is

A guide and two read-only tools for moving from one FortiCNAPP (formerly Lacework) tenant to another.

## Project structure

```
README.md                 # Overview, key facts, tools
docs/01..08-*.md          # One file per phase, in run order
docs/aws-resources.md     # What the AWS integrations create
templates/change-runbook.md  # Per-environment change template
scripts/inventory.sh      # Read-only tenant inventory (lacework CLI, jq)
scripts/compare.py        # Two inventories in, checklist out. Standard library only
tests/                    # unittest suite for compare.py
```

## Rules for the tools

- Both tools only read. Never add a call that changes a tenant.
- Never write a secret: agent tokens, API keys, external IDs, alert channel settings, registry tokens.
- `compare.py` stays standard library only, Python 3.10 or later.
- Add a test for each new check. Run `python3 -m unittest discover -s tests -v` before you push.

## Rules for the docs

- State only what a source backs: the FortiCNAPP docs, a public module or chart, or behaviour verified in a lab.
- Mark anything untested as untested.
- Give the impact and the rollback for every change.

## Style

- Write in STE-Lite: the ASD-STE100 writing rules, without its approved-word dictionary.
  - One instruction per sentence.
  - Active voice, present tense.
  - Procedure sentences of 20 words or fewer. Descriptive sentences of 25 words or fewer.
  - Positive commands. For a real prohibition, put "never" or "do not" directly before the verb.
  - One term for each concept in a file.
- Casual tone. Contractions are fine.
- Refer only to public sources.
- Make sure no example, sample or screenshot identifies a customer, a tenant or an account.
- External links in Markdown open in a new tab: use `<a href="..." target="_blank">`.
