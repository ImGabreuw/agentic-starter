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

Allow `actions/checkout`, `actions/cache/restore`, `actions/cache/save`, `dorny/paths-filter`, `aquaproj/aqua-installer`, `astral-sh/setup-uv` and `zizmorcore/zizmor-action`. If the allowlist checks composite dependencies, also permit `github/codeql-action/upload-sarif` (referenced by zizmor but not executed).

#### Fork pull request workflows

- Select **Require approval for all external contributors**.
- Keep write tokens and secrets unavailable to fork pull requests.

#### Workflow permissions

- Select **Read repository contents and packages permissions**.
- Disable **Allow GitHub Actions to create and approve pull requests**.

Review external contributions, especially workflow and scanner-configuration changes, before approving workflow execution. Do not use `pull_request_target` to execute untrusted PR code.

### Settings > Rules > Rulesets

Manually run **Actions > CI > Run workflow** on `master` first to register the required status check and populate the scanner caches.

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

### CI behavior

- Pull requests use the checked-out Git history to detect relevant changes. Semgrep compares findings against the pull request base commit; scanner-policy changes trigger a full scan.
- OSV-Scanner reports all detected vulnerabilities, but only high or critical findings (CVSS 7.0 or greater, or an explicit high/critical advisory severity) block CI. Findings without severity remain visible and non-blocking; scanner execution errors still fail CI.
- The full security audit runs manually and every Saturday at 06:23 UTC. Merge queue checks, if enabled, also run without path filtering.
- Only manual and scheduled runs on the default branch save scanner caches; pull request and merge queue jobs can restore them. Rerun CI on `master` after updating scanner versions to warm the new caches.
- Keep the included security check within the five-minute job timeout. Revisit the runner and scan scope as the project grows.

## 2. Next steps

Complete the following checklist according to the project's technology stack:

- [ ] Create linting and formatting configuration files.
- [ ] Create automated test files.
- [ ] Integrate linting and tests into `.github/workflows/ci.yml` as blocking checks.
- [ ] Add the project's package ecosystem to `.github/dependabot.yml` (use a seven-day cooldown) and commit applicable lockfiles.
- [ ] Confirm OSV-Scanner detects the project's dependencies (empty repositories may have no lockfiles).
