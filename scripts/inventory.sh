#!/usr/bin/env bash
# Read-only inventory of one FortiCNAPP tenant.
#
# Usage: scripts/inventory.sh <lacework-cli-profile> [output-dir]
#
# Writes one JSON file per object type, plus summary.md.
# It calls only GET endpoints. It changes nothing in the tenant.
# Secrets are left out: agent access tokens, registry server tokens,
# alert channel settings and cloud credentials are never written.

set -euo pipefail

PROFILE="${1:?usage: inventory.sh <profile> [output-dir]}"
OUT="${2:-inventory-${PROFILE}-$(date +%Y%m%d-%H%M%S)}"

command -v lacework >/dev/null || { echo "lacework CLI not found" >&2; exit 1; }
command -v jq >/dev/null || { echo "jq not found" >&2; exit 1; }

umask 077
mkdir -p "$OUT"

api() {
  # $1 = API v2 path. Prints the JSON body. Exits if the call fails.
  local body
  if ! body=$(lacework api get "$1" -p "$PROFILE" --noninteractive 2>/dev/null); then
    echo "ERROR: GET $1 failed. Check the profile, the API key and its permissions." >&2
    exit 2
  fi
  if ! jq -e . >/dev/null 2>&1 <<<"$body"; then
    # The CLI prints a plain-text message when an object type has no entries.
    echo "note: GET $1 returned no JSON (usually none configured), recorded as empty" >&2
    body='{"data":[]}'
  fi
  printf '%s' "$body"
}

# Preflight: stop before writing anything if the profile can't read the tenant.
if ! lacework api get /api/v2/CloudAccounts -p "$PROFILE" --noninteractive >/dev/null 2>&1; then
  echo "ERROR: profile '$PROFILE' can't read the tenant. Check 'lacework configure list'." >&2
  exit 2
fi

echo "Inventory of profile '$PROFILE' into $OUT"

# Cloud accounts. The account key is the AWS account id, Azure tenant id or GCP id.
api /api/v2/CloudAccounts | jq '[(.data // [])[] | {
    type, name, enabled: (.enabled == 1), ok: (.state.ok // null),
    account: (
      .data.awsAccountId
      // ((.data.crossAccountCredentials.roleArn // "") | capture("arn:aws:iam::(?<a>[0-9]+):") | .a)
      // .data.tenantId // .data.id // .data.projectId // null),
    roleName: ((.data.crossAccountCredentials.roleArn // null) | if . then sub(".*:role/"; "") else null end),
    queueUrl: (.data.queueUrl // null)
  }] | sort_by(.type, .account, .name)' > "$OUT/cloud-accounts.json"

api /api/v2/ContainerRegistries | jq '[(.data // [])[] | {
    type, name, enabled: (.enabled == 1),
    registryType: (.data.registryType // null),
    registryDomain: (.data.registryDomain // null)
  }] | sort_by(.name)' > "$OUT/container-registries.json"

# Code repositories that Code Security has scanned. A tenant without Code Security
# can refuse this call, so a failure gives an empty list, not an exit.
if repos=$(lacework api get /api/v2/CodeSec/repositories/summary -p "$PROFILE" --noninteractive 2>/dev/null); then
  jq '[(.data // [])[] | {provider, repository, defaultBranch}] | sort_by(.repository)' \
    <<<"$repos" > "$OUT/code-repositories.json"
else
  echo "NOTE: no Code Security data read. code-repositories.json is empty." >&2
  echo '[]' > "$OUT/code-repositories.json"
fi

# Alert channels: type and name only. The settings hold webhook URLs and keys.
api /api/v2/AlertChannels | jq '[(.data // [])[] | {
    intgGuid, type, name, enabled: (.enabled == 1)
  }] | sort_by(.type, .name)' > "$OUT/alert-channels.json"

channel_names=$(jq 'map({(.intgGuid): .name}) | add // {}' "$OUT/alert-channels.json")

api /api/v2/AlertRules | jq --argjson ch "$channel_names" '[(.data // [])[] | {
    name: .filters.name, enabled: (.filters.enabled == 1),
    severity: .filters.severity, category: .filters.category,
    eventCategory: .filters.eventCategory, source: .filters.source,
    channels: [(.intgGuidList // [])[] | ($ch[.] // .)],
    resourceGroupCount: ((.filters.resourceGroups // []) | length)
  }] | sort_by(.name)' > "$OUT/alert-rules.json"

api /api/v2/ReportRules | jq --argjson ch "$channel_names" '[(.data // [])[] | {
    name: .filters.name, enabled: (.filters.enabled == 1),
    severity: .filters.severity,
    channels: [(.intgGuidList // [])[] | ($ch[.] // .)],
    reports: ((.reportNotificationTypes // {}) | to_entries | map(select(.value == true) | .key))
  }] | sort_by(.name)' > "$OUT/report-rules.json"

api /api/v2/ResourceGroups | jq '[(.data // [])[] | select((.isDefaultBoolean // false) | not) | {
    type: (.resourceType // .type), name: (.resourceGroupName // .name),
    enabled: (.enabled == 1)
  }] | sort_by(.type, .name)' > "$OUT/resource-groups.json"

api /api/v2/TeamUsers | jq '[(.data // [])[] | {
    email, name, type, enabled: (.userEnabled == 1),
    lastLoginTime: (.lastLoginTime // null)
  }] | sort_by(.email)' > "$OUT/team-users.json"

# Agent access tokens: alias and state only. Never the token value.
api /api/v2/AgentAccessTokens | jq '[(.data // [])[] | {
    tokenAlias, enabled: (.tokenEnabled == 1), createdTime
  }] | sort_by(.tokenAlias)' > "$OUT/agent-tokens.json"

api /api/v2/VulnerabilityExceptions | jq '[(.data // [])[] | {
    exceptionName, exceptionType, exceptionReason,
    enabled: ((.state // 1) == 1)
  }] | sort_by(.exceptionName)' > "$OUT/vulnerability-exceptions.json"

api /api/v2/AlertProfiles | jq '[(.data // [])[] | select(.alertProfileId | startswith("LW_") | not) | {
    alertProfileId, extends: (.extends // null)
  }] | sort_by(.alertProfileId)' > "$OUT/alert-profiles-custom.json"

policies=$(api /api/v2/Policies)
jq '[(.data // [])[] | select(.owner != "Lacework") | {
    policyId, title, policyType, severity, enabled, alertEnabled,
    queryId, evalFrequency, alertProfile, tags
  }] | sort_by(.policyId)' <<<"$policies" > "$OUT/policies-custom.json"
# State of every policy, so the target tenant can match enable and severity choices.
jq '[(.data // [])[] | {policyId, owner, enabled, alertEnabled, severity}] | sort_by(.policyId)' \
  <<<"$policies" > "$OUT/policies-state.json"
if [ "$(jq '[.[] | select(.owner == "Lacework")] | length' "$OUT/policies-state.json")" = "0" ] \
   && [ "$(jq length "$OUT/policies-state.json")" != "0" ]; then
  echo "WARN: no policies owned by 'Lacework'. Built-in and custom policies can't be told apart." >&2
fi

api /api/v2/Queries | jq '[(.data // [])[] | select(.owner != "Lacework") | {
    queryId, queryText
  }] | sort_by(.queryId)' > "$OUT/queries-custom.json"

# Agents. The CLI prints nothing when there are none.
agents=$(lacework agent list -p "$PROFILE" --noninteractive --json 2>/dev/null || true)
jq -e 'type == "array"' >/dev/null 2>&1 <<<"$agents" || agents='[]'
jq '[.[] | {hostname, os, agentVersion, status, mode,
    cluster: (.tags.KubernetesCluster // .tags.Cluster // null),
    cloudAccount: (.tags.Account // .tags.ProjectId // null)}] | sort_by(.hostname)' \
  <<<"$agents" > "$OUT/agents.json"

# Summary.
{
  echo "# Tenant inventory: $PROFILE"
  echo
  echo "Taken $(date -u +%Y-%m-%dT%H:%MZ). Read-only. Secrets left out."
  echo
  echo "| Object | Count |"
  echo "|---|---|"
  for f in cloud-accounts container-registries code-repositories alert-channels alert-rules report-rules \
           resource-groups team-users agent-tokens vulnerability-exceptions \
           alert-profiles-custom policies-custom queries-custom agents; do
    echo "| $f | $(jq length "$OUT/$f.json") |"
  done
  echo
  echo "## Cloud integrations"
  echo
  echo "| Type | Account | Name | Enabled | OK |"
  echo "|---|---|---|---|---|"
  jq -r '.[] | "| \(.type) | \(.account // "-") | \(.name) | \(.enabled) | \(.ok) |"' "$OUT/cloud-accounts.json"
  echo
  echo "## Agents by version and status"
  echo
  echo "| Agent version | Status | Count |"
  echo "|---|---|---|"
  jq -r 'group_by([.agentVersion, .status])[] | "| \(.[0].agentVersion) | \(.[0].status) | \(length) |"' "$OUT/agents.json"
  echo
  echo "## Policies changed from the default"
  echo
  echo "Custom policies: $(jq length "$OUT/policies-custom.json")."
  echo "Built-in policies disabled here: $(jq '[.[] | select(.owner == "Lacework" and .enabled == false)] | length' "$OUT/policies-state.json")."
  echo "Many are off by default. Use compare.py to find the ones that differ between tenants."
  echo
  echo "Policy exceptions are not listed. Read them per policy in the console or with"
  echo "\`lacework policy-exception list <policy-id>\`."
} > "$OUT/summary.md"

echo "Done. Read $OUT/summary.md"
