# 7. Cutover and rollback

## Order

1. Set up the new tenant, the SIEM channel, the container registry and Code Security. Do this once.
2. Start with dev and work up to production, one environment at a time:
   1. Connect the cloud accounts.
   2. Move the agents. Move one service first.
   3. Soak for the period your change board sets.
3. Decommission after production soaks.

Run `compare.py` before you start an environment.

## Checks

- [ ] The new integration shows OK. The old integration still shows OK.
- [ ] Account resources and CloudTrail events show in the new tenant.
- [ ] New tasks or hosts show in the new tenant.
- [ ] Old tasks go inactive in the old tenant.
- [ ] Service health checks are normal after the deploy.
- [ ] A test alert reaches the SIEM, tagged with the new tenant.
- [ ] Registry images show in **Vulnerabilities > Containers** in the new tenant.
- [ ] A test pull request gets the FortiCNAPP check from the new tenant.

## Rollback

| Change | Rollback |
|---|---|
| Cloud integration | Delete the new integration and its resources |
| ECS agents | Previous task definition revision |
| Host agents | Old token in `config.json` |
| Kubernetes agents | `helm rollback` |
| SIEM channel | Disable the new channel |
| Container registry | Delete the new integration and its role |
| Code Security (GitHub app) | Delete the new codespace. Install for the old tenant again |
| Code Security (pipeline) | Old secret values in GitHub |

The old tenant keeps running. A rollback is a config change.

## Risks

| Risk | Mitigation |
|---|---|
| A service fails to start after the deploy | Move one service first. Keep the previous revision |
| Agents don't connect | Check the first service before the rest |
| Duplicate alerts | Tag by tenant in the SIEM. Tell the SOC |
| A rule or policy setting is missing | Run `compare.py` before you start an environment |
| Fewer behaviour alerts at first | Expected while baselines build |
| History lost | Export before the old tenant closes |
| Pull requests blocked during the GitHub app switch | Remove the required FortiCNAPP check for the switch |
