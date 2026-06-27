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
