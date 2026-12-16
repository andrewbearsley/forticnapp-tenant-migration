# FortiCNAPP tenant migration

A guide and two read-only tools to move from one <a href="https://www.fortinet.com/products/forticnapp" target="_blank">FortiCNAPP</a> (formerly Lacework) tenant to another, for example after a merger, a tenant consolidation or a region move.

There's no tenant-to-tenant copy. You connect your clouds and agents to the new tenant, run both tenants side by side, then retire the old one.

```mermaid
flowchart LR
    subgraph AWS["Your AWS accounts"]
        R1["IAM role A"]
        W["Workloads with agents"]
        R2["IAM role B"]
    end
    R1 --> OLD["Old tenant"]
    W -- "old token" --> OLD
    W -. "new token" .-> NEW["New tenant"]
    R2 --> NEW
    OLD --> SIEM["SIEM"]
    NEW --> SIEM
```

## Key facts

- **A cloud account can connect to both tenants at the same time.** Each tenant uses its own IAM role and external ID.
- **An agent reports to one tenant.** A new access token and a rolling deploy move it. Coverage stays on.
- **The agent image stays the same.** The server URL changes only if the region changes.
- **History stays in the old tenant.** Export what you need before it closes.

## Phases

```mermaid
flowchart LR
    P1["1. Plan"] --> P2["2. New tenant"] --> P3["3. SIEM"]
    P3 --> P4
    subgraph ENV["6. For each environment, lowest first"]
        P4["4. Cloud accounts"] --> P5["5. Agents"] --> S["Soak"]
    end
    S --> P7["7. Decommission"]
```

| Phase | Production impact | Rollback |
|---|---|---|
| [1. Plan and inventory](docs/01-plan-and-inventory.md) | None | n/a |
| [2. Set up the new tenant](docs/02-new-tenant-setup.md) | None | n/a |
| [3. Alerting and SIEM](docs/03-alerting-and-siem.md) | None. Duplicate alerts during the overlap | Disable the new channel |
| [4. Cloud accounts](docs/04-cloud-accounts-aws.md) | None on workloads. Adds IAM roles | Delete the new stack |
| [5. Agents](docs/05-agents.md) | One rolling deploy per service | Previous deployment revision |
| [6. Cutover and rollback](docs/06-cutover-validation-rollback.md) | Order, checks and risks for each environment | n/a |
| [7. Decommission](docs/07-decommission.md) | None | Not possible after the old tenant closes |

Do phases 4 and 5 for one environment at a time, lowest first. The cloud account steps cover AWS. Azure and GCP follow the same pattern. Use the [change runbook template](templates/change-runbook.md) for each environment.

## Tools

| Tool | Purpose |
|---|---|
| `scripts/inventory.sh` | Lists what a tenant has: integrations, agents, tokens, alerting, policies, users. Secrets stay out |
| `scripts/compare.py` | Compares two inventories. Prints a checklist of what the new tenant still needs |

```bash
scripts/inventory.sh old-profile inventory/old
scripts/inventory.sh new-profile inventory/new
python3 scripts/compare.py inventory/old inventory/new --out checklist.md
```

You need the <a href="https://docs.fortinet.com/document/forticnapp/latest/cli-reference" target="_blank">lacework CLI</a>, `jq`, Python 3.10 or later, and a read-only API key for each tenant.

## Use with an AI agent

The <a href="https://github.com/andrewbearsley/forticnapp-lacework-skill" target="_blank">forticnapp-lacework skill</a> lets Claude Code, Codex or GitHub Copilot read a tenant with the same CLI. For example:

- "List the cloud integrations in the old tenant, with account and status."
- "Which agents report to the old tenant, by ECS service or cluster?"
- "Run the inventory on both profiles, compare them, and explain what's left."

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Disclaimer

A community project under the MIT licence. It isn't an official Fortinet product and isn't supported by Fortinet. Test in a non-production environment first. Follow your own change process. Check the <a href="https://docs.fortinet.com/product/forticnapp" target="_blank">FortiCNAPP documentation</a> for current behaviour.
