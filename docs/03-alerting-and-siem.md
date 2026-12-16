# 3. Alerting and SIEM

Alert channels belong to a tenant. Create new channels in the new tenant, then run both feeds during the move.

```mermaid
flowchart LR
    OLD["Old tenant"] -- "old channel" --> SIEM["SIEM"]
    NEW["New tenant"] -- "new channel" --> SIEM
```

1. List the old channels and rules from the inventory.
2. Create the same channel types in the new tenant. Give the new channel its own credentials, such as a new Splunk HEC token. An email channel needs only the same recipients.
3. Create the alert rules.
4. In the SIEM, tag events with the source tenant.
5. Turn on the new channel when the first environment moves.

Tools that call the FortiCNAPP API need a new API key and the new tenant URL.

During the overlap, both tenants send cloud alerts for accounts connected to both. Tell the SOC the dates.

**Rollback:** disable the new channel.
