# 4. Registries and Code Security

Container registries and code repositories connect to a tenant once, not per environment. Do this phase once, before the first environment moves.

Check the inventory first. `container-registries.json` lists the registry integrations. `code-repositories.json` lists the repositories that Code Security has scanned.

## Container registry (Amazon ECR)

The new tenant reads the registry with its own IAM role. The old integration keeps running until [8. Decommission](08-decommission.md).

1. In the new tenant, go to **Settings > Integrations > Container registries**.
2. Click **+ Add New**. Select **Amazon Container Registry (ECR)**, then **AWS IAM Role**.
3. Copy the external ID from the form.
4. In the AWS account that holds the registry, create a new IAM role:
   - Trusted entity: AWS account `434813966438`, role `lacework-platform`.
   - Condition: the external ID from step 3.
   - Policy: the AWS managed policy `AmazonEC2ContainerRegistryReadOnly`.
   - Name: one that the old tenant's role doesn't use.
5. In the form, enter a name, the role ARN and the registry domain. The domain format is `<account-id>.dkr.ecr.<region>.amazonaws.com`, with no `https://`.
6. Click **Save**.
7. Wait for the first assessment. The status shows **Integration Successful** only after it completes.
8. Go to **Vulnerabilities > Containers**. Select **Last 24 hours**. Check that images from the registry show.

The integration polls the registry every 15 minutes. It scans the latest five tags per repository, up to 1,000 repositories.

**Impact:** none on workloads. The role can only read the registry.

**Rollback:** delete the new integration, then the new role.

If the inventory shows an inline scanner in CI, or a proxy scanner, those use a token per tenant. Create a new token in the new tenant and update the pipeline or the scanner configuration.

## Code Security

Code Security connects in one of two ways. Use the one the old tenant uses.

| Way | Where it shows in the old tenant | What moves it |
|---|---|---|
| Source control integration (GitHub app) | **Settings > Integrations > Code security** lists a codespace. A codespace is a GitHub organisation | Install the integration for the new tenant |
| CI pipeline (GitHub Actions) | Repositories have a workflow that uses `lacework/code-security-action` | New secret values in GitHub |

### Copy the settings first

1. In the old tenant, go to **Settings > Integrations > Code security > Settings**. Record the global settings for applications (SCA, SBOM, SAST) and for IaC.
2. Open the codespace with **See details**. Record the codespace and repository settings, and the exceptions.
3. Set the same values in the new tenant.

A repository with a `.lacework/codesec.yaml` file in its default branch keeps its settings in that file. Those settings apply in the new tenant with no change.

### Source control integration (GitHub)

You need **Owner** permission on the GitHub organisation.

A GitHub app installs once per organisation. We haven't tested whether one organisation can connect to two tenants at the same time. Plan for a short gap with no pull request checks, and do it in a quiet period.

1. Check the organisation's branch protection rules. If they require the FortiCNAPP status check, remove that requirement for the switch. Pull requests can't merge without it.
2. In the new tenant, go to **Settings > Integrations > Code security**. Click **Add integration**.
3. Select **Git provider**, then **GitHub**.
4. Click **Go to GitHub**. Select the organisation, then **Configure**.
5. Select **All repositories**, or the same repositories as the old tenant.
6. Click **Install & Authorize**. GitHub returns you to the console.
7. Check that the new tenant lists the codespace with the status **Installed**.

If step 7 fails because the app is already installed, switch the organisation:

1. In the old tenant, go to **Settings > Integrations > Code security**.
2. On the codespace, select **Delete**. Follow the offboarding steps it shows for GitHub.
3. Do steps 2 to 7 above again.

After the switch:

1. Wait for the first scan. The new tenant scans the default branch of all repositories.
2. Open a test pull request. Check that the FortiCNAPP check and comment show.
3. Put back the required status check from step 1, if you removed it.

**Impact:** no FortiCNAPP checks on pull requests during the switch. Builds and deployments don't change.

**Rollback:** delete the codespace in the new tenant. Install the integration for the old tenant again.

### CI pipeline (GitHub Actions)

1. In the new tenant, create an API key for the pipeline: **Settings > Configuration > API keys**.
2. In GitHub, update the secrets `LW_ACCOUNT`, `LW_SUBACCOUNT`, `LW_API_KEY` and `LW_API_SECRET`. Set them at organisation level, or per repository.
3. Run the workflow on a test pull request. Check that the results show in the new tenant.

**Impact:** none. The next run reports to the new tenant.

**Rollback:** set the old secret values again. Keep the old API key until decommission.

## History

Registry scan results and code findings stay in the old tenant. The new tenant starts again from its first scans. Export what you must keep before [8. Decommission](08-decommission.md).
