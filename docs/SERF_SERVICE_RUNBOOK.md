# Serf Service Runbook

## Initialize state

```bash
python3 -m serf_service.cli init --state-dir /path/to/serf-state
```

## Create a workflow

```bash
python3 -m serf_service.cli create-workflow --workflow-type regression --state-dir /path/to/serf-state
```

## Inspect a workflow

```bash
python3 -m serf_service.cli status --workflow-id <workflow-id> --state-dir /path/to/serf-state
```

## List workflows

```bash
python3 -m serf_service.cli list --state-dir /path/to/serf-state
```

## Recover incomplete workflows

```bash
python3 -m serf_service.cli recover --state-dir /path/to/serf-state
```

## Audit directory resolution

Serf state and audit writes use the same resolver order:

1. explicit `audit_dir`
2. `EXECUTION_AUDIT_DIR`
3. `SERF_STATE_DIR/audit`
4. `state_dir/audit` fallback for tests and explicit state-scoped calls

The wrapper supports a safe shadow mode:

```bash
bash serf-adapter/bin/run-three-turn-regression-with-state.sh --dry-run
```

Dry-run mode creates local Serf state and audit events without calling the live `vmRouter` regression flow.

## Detect orphans from a VM ledger export

```bash
python3 -m serf_service.cli detect-orphans --state-dir /path/to/serf-state --ledger-json /path/to/ledger.json
```

## Runtime rules

- `vmRouter` remains execution authority
- Serf coordinates workflows only
- terminal VM evidence is required
- `executor_status` is ledger status, not process health
- the audit trail must not store secrets
- repository mutations require `diff_hash` or `commit_sha`
