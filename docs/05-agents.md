# 5. Agents

To move an agent, give it a new access token. The image and the agent version stay the same.

An agent reads one token, so it reports to one tenant. A rolling deploy moves the workloads. New tasks report to the new tenant. Old tasks report to the old tenant until they stop.

```mermaid
sequenceDiagram
    participant ECS as ECS service
    participant OLD as Old tenant
    participant NEW as New tenant
    Note over ECS: Revision N, old token
    ECS->>OLD: All tasks report
    Note over ECS: Deploy revision N+1, new token
    ECS->>NEW: New tasks report
    ECS->>OLD: Old tasks report until they stop
    Note over ECS: Deploy done
    ECS->>NEW: All tasks report
```

In the new tenant, behaviour baselines start again. New agents show in the console in about an hour.

## Server URL

Change it only if the region changes.

| Region | URL |
|---|---|
| US | `https://api.lacework.net` |
| US-02 | `https://aprodus2.agent.lacework.net` |
| EU | `https://api.fra.lacework.net` |
| Australia and New Zealand | `https://auprodn1.agent.lacework.net` |

## ECS on Fargate

The sidecar and the embedded agent both read `LaceworkAccessToken` and `LaceworkServerUrl` from the application container.

1. Store the new token as a new secret in AWS Secrets Manager.
2. Give the task execution role read access to the new secret.
3. Create a new task definition revision that points `LaceworkAccessToken` at the new secret.
4. Update the service.
5. Check the new tasks show in the new tenant.

**Impact:** one rolling task replacement per service, the same as a release.
**Rollback:** update the service to the previous revision.

Is the token in the image? Move it to the task definition first, as a separate change.

## ECS on EC2 and EKS Fargate

The agent runs as a sidecar, an embedded agent or a host agent. Change the token where that agent reads it: the task definition, the pod spec or the host config.

## Linux hosts

1. Set the new token in `/var/lib/lacework/config/config.json`: `{"tokens": {"accesstoken": "<token>"}}`.
2. Push the change with your usual tool, for example Systems Manager or Ansible.
3. Update launch templates and images for new hosts.

The Administration Guide says the agent applies `config.json` changes within 60 seconds. Test a token change on one host first.

**Rollback:** set the old token again.

## Kubernetes

1. Write the new token to a values file, for example `token.yaml` with `laceworkConfig.accessToken: <token>`.
2. Upgrade with the chart version you run now, so the agent version stays the same:

   ```bash
   helm upgrade lacework-agent lacework/lacework-agent -n lacework \
     --version <current chart version> --reuse-values -f token.yaml
   ```

3. Delete `token.yaml`.

**Rollback:** `helm rollback lacework-agent -n lacework`.

## Windows

Set the token in the agent configuration file. See the Administration Guide, "Configure Windows Agent Using the Configuration File".
