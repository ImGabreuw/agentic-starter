# Agentic Starter

Language-agnostic repository template with automated security checks using GitHub Actions.

## 1. Repository setup

Create a repository using **Use this template** and apply the following settings.
To reuse this repository as a template, enable **Template repository** under Settings > General.

### Settings > General

| Setting | Value |
|---|---|
| Default branch | `master` |
| Allow merge commits | Disabled |
| Allow squash merging | Enabled |
| Allow rebase merging | Disabled |
| Allow auto-merge | Disabled |
| Automatically delete head branches | Enabled |

### Settings > Actions > General

#### Actions permissions

- Allow only the actions required by the repository, including their dependencies.
- Enable **Require actions to be pinned to a full-length commit SHA**.

The workflow uses `actions/checkout`, `zizmorcore/zizmor-action` and `actions/upload-artifact`. If the allowlist checks composite dependencies, also permit `github/codeql-action/upload-sarif` (referenced by zizmor but not executed).

#### Fork pull request workflows

- Select **Require approval for all external contributors**.
- Keep write tokens and secrets unavailable to fork pull requests.

#### Workflow permissions

- Select **Read repository contents and packages permissions**.
- Disable **Allow GitHub Actions to create and approve pull requests**.

Review external contributions, especially workflow, script and scanner-configuration changes, before approving workflow execution. Do not use `pull_request_target` to execute untrusted PR code.

### Settings > Rules > Rulesets

Manually run **Actions > CI > Run workflow** on `master` first to register the required status check.

Create a new branch ruleset:

| Setting | Value |
|---|---|
| Ruleset name | `Protect master` |
| Enforcement status | Active |
| Bypass list | Empty |
| Target branches | Default branch |
| Required approvals | 0 |

Enable:

- Restrict deletions.
- Require linear history.
- Require a pull request before merging.
- Require conversation resolution before merging.
- Require status checks to pass.
  - Required check: `security-check`.
  - Require branches to be up to date before merging.
- Block force pushes.

Branch rulesets may require a paid plan for private repositories.

### Settings > Advanced Security

Enable the following features where available:

- Dependency graph.
- Dependabot alerts.
- [Dependabot malware alerts](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-malware-alerts).
- Dependabot security updates.
- Private vulnerability reporting.

#### Secret push protection

Repository-level push protection is disabled by default, including for public repositories. Enable it explicitly:

1. Open **Settings > Advanced Security**.
2. Under **Secret Protection**, enable **Secret scanning** if it is not already enabled.
3. Next to **Push protection**, click **Enable**.

This is free for public repositories; private repositories may require an eligible plan.

[GitHub push protection documentation](https://docs.github.com/en/code-security/concepts/secret-security/push-protection#push-protection-for-repositories).

## 2. Next steps

Complete the following checklist according to the project's technology stack:

- [ ] Create linting and formatting configuration files.
- [ ] Create automated test files.
- [ ] Integrate linting and tests into `.github/workflows/ci.yml` as blocking checks.
- [ ] Add the project's package ecosystem to `.github/dependabot.yml` and commit applicable lockfiles.

## 3. Delivery (optional)

Run **Actions > CI > Run workflow** on `master` with `deliver` enabled to produce a checked source archive and SHA-256 checksums. The workflow does not deploy or publish releases.
