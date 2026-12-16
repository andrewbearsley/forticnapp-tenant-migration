# Change runbook: FortiCNAPP tenant migration, `<environment>`

Copy this file per environment. The container registry and Code Security move once, in [4. Registries and Code Security](../docs/04-registries-and-code-security.md).

| | |
|---|---|
| Change | Move `<environment>` to the new FortiCNAPP tenant |
| Change owner | `<name>` |
| Rollback owner | `<name>` |
| Window | `<date, time, time zone>` |

## Scope

| Cloud account | Integrations | Method |
|---|---|---|
| `<id>` | `<Configuration, CloudTrail, Agentless>` | `<console wizard, CloudFormation or Terraform>` |

| Workload | Agent type | Token source |
|---|---|---|
| `<ECS service, Helm release or host group>` | `<sidecar, DaemonSet or host agent>` | `<secret, values file or config management>` |

## Before the window

- [ ] `compare.py` shows no open items apart from cloud integrations and expected differences.
- [ ] The new token is stored where the workloads read it.
- [ ] The SOC knows the dates.

## Steps

| # | Step | Expected result |
|---|---|---|
| 1 | Connect `<account>` to the new tenant | Integration OK in the new tenant. Deployment History shows every type succeeded |
| 2 | Check the old integration | Still OK |
| 3 | Move `<first workload>` to the new token | Deploy completes. Health checks pass |
| 4 | Check `<first workload>` in the new tenant | Agents show within an hour |
| 5 | Repeat steps 3 and 4 for the other workloads | As above |

## Validation

Use the checks in [7. Cutover and rollback](../docs/07-cutover-validation-rollback.md).

## Impact

- Cloud integrations: none on workloads. New IAM roles, plus the changes in [5. Cloud accounts](../docs/05-cloud-accounts-aws.md).
- Agents: one rolling restart per containerised workload. Host agents take a config change. Same agent version.
- Coverage: workloads report to the old or the new tenant throughout. Behaviour baselines start again in the new tenant.

## Risks

| Risk | Mitigation |
|---|---|
| A workload fails to start after the deploy | Move one workload first. Keep the previous revision |
| Agents don't connect | Check the first workload before the rest |

## Rollback

Roll back if a workload fails its health checks, or if agents don't show in the new tenant within two hours.

| Change | Action |
|---|---|
| Integration | Delete the new integration and its resources |
| Containerised agents | Deploy the previous revision |
| Host agents | Set the old token again |
