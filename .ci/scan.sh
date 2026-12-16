#!/usr/bin/env bash
set -euo pipefail

# Linux x64. Download only tools needed for this scan and verify pinned hashes.
# Update each version and digest together, using the project's published release checksums.
readonly GITLEAKS_VERSION=8.30.1
readonly GITLEAKS_SHA=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
readonly OSV_VERSION=2.7.1
readonly OSV_SHA=fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
readonly ACTIONLINT_VERSION=1.7.12
readonly ACTIONLINT_SHA=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
readonly SEMGREP_VERSION=1.189.0

root="$(git rev-parse --show-toplevel)"
cd "$root"
work="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/security.XXXXXXXX")"
readonly work
trap 'rm -rf -- "$work"' EXIT

download_verified() {
  local url="$1" hash="$2" dest="$3"
  curl --fail --silent --show-error --location --proto '=https' \
    --proto-redir '=https' --max-time 90 --retry 2 --output "$dest" "$url"
  printf '%s  %s\n' "$hash" "$dest" | sha256sum --check --strict
}

case "${1:-}" in
  secrets)
    download_verified \
      "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" \
      "$GITLEAKS_SHA" "$work/gitleaks.tar.gz"
    tar -xzf "$work/gitleaks.tar.gz" -C "$work" gitleaks
    if [[ "${SCAN_BASE:-}" =~ ^[a-f0-9]{40}$ ]] && git cat-file -e "${SCAN_BASE}^{commit}" 2>/dev/null; then
      "$work/gitleaks" git --log-opts="${SCAN_BASE}..HEAD" --redact=100 --no-banner .
    else
      "$work/gitleaks" git --log-opts='--all' --redact=100 --no-banner .
    fi
    # Covers current files, including content introduced by a merge.
    "$work/gitleaks" dir --redact=100 --no-banner --max-target-megabytes=5 .
    ;;
  dependencies)
    # Skip the download entirely only in a pristine template/docs-only project.
    # Any additional tracked non-documentation file is checked; unknown
    # ecosystems produce an explicit no-coverage message rather than a false claim.
    if python3 .ci/repo_policy.py --empty-project; then
      echo 'No application files yet; dependency scan not applicable.'
      exit 0
    fi
    download_verified \
      "https://github.com/google/osv-scanner/releases/download/v${OSV_VERSION}/osv-scanner_linux_amd64" \
      "$OSV_SHA" "$work/osv-scanner"
    chmod 700 "$work/osv-scanner"
    # No source/build execution. OSV's online API receives dependency identifiers.
    set +e
    "$work/osv-scanner" scan source --recursive --no-resolve \
      --no-call-analysis=all --no-ignore .
    status=$?
    set -e
    if [[ "$status" == 128 ]]; then
      if python3 .ci/repo_policy.py --has-manifest; then
        echo '::error::Manifest detected, but no packages found. Configure a supported lockfile or scanner.'
        exit 1
      fi
      echo '::warning::No known dependencies identified. Confirm ecosystem coverage.'
      exit 0
    fi
    exit "$status"
    ;;
  sast)
    if python3 .ci/repo_policy.py --empty-project; then
      echo 'No application files yet; SAST not applicable.'
      exit 0
    fi
    # pip installs only prebuilt wheels; no app dependencies and no source builds.
    # The Semgrep version is fixed; its transitive wheel dependencies are
    # resolved by pip. For stricter tool supply-chain control, lock their hashes.
    python3 -m venv "$work/semgrep-env"
    PIP_CONFIG_FILE=/dev/null "$work/semgrep-env/bin/python" -m pip \
      --isolated --disable-pip-version-check install --no-cache-dir \
      --only-binary=:all: --index-url https://pypi.org/simple "semgrep==$SEMGREP_VERSION"
    "$work/semgrep-env/bin/semgrep" scan --config p/security-audit \
      --metrics=off --disable-version-check --error --strict --jobs=1 \
      --no-git-ignore --exclude .git .
    ;;
  actionlint)
    download_verified \
      "https://github.com/rhysd/actionlint/releases/download/v${ACTIONLINT_VERSION}/actionlint_${ACTIONLINT_VERSION}_linux_amd64.tar.gz" \
      "$ACTIONLINT_SHA" "$work/actionlint.tar.gz"
    tar -xzf "$work/actionlint.tar.gz" -C "$work" actionlint
    "$work/actionlint" -color
    ;;
  *)
    echo 'Usage: bash .ci/scan.sh {secrets|dependencies|sast|actionlint}' >&2
    exit 2
    ;;
esac
