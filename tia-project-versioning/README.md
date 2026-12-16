# TIA Portal project versioning

This hierarchy records the procedure and repository-side metadata used to
version the Schlenker TIA Portal V19 project. Native TIA workspaces remain
outside this Git repository.

## Current baseline

- Version: `v0013`
- Native project root:
  `C:\Tia Projects\Development\Schlenker_v0013\Schlenker_v0013`
- Native project file: `Schlenker_v0013.ap19`
- External local vault: `C:\Tia Projects\VersionControl\Schlenker`

The baseline is not considered registered until the external vault contains
`manifests\v0013.json`, `snapshots\v0013.zip`, `current.json`, and an immutable
promotion receipt. The snapshot command refuses to run while TIA Portal is
open.

## Lifecycle

1. **Read-only inspection:** create a disposable run copy. Do not increment the
   engineering version.
2. **New functionality:** keep the approved version immutable and create the
   next sequential candidate, for example `v0013` to `v0014`, using a supported
   TIA Portal V19 operation.
3. **Candidate validation:** compile and validate the candidate offline. Record
   evidence and confirm that the approved source hash did not change.
4. **Approval:** create the immutable snapshot and manifest for the candidate.
   Update `current.json` only after operator approval.
5. **Failure or rejection:** retain the candidate as such or discard only the
   disposable working copy. The previously approved version remains current.

Online access, PLC reads, downloads, controller state changes, connection
changes, and memory writes are not part of this versioning lifecycle and keep
their separate authorization gates.

## External vault layout

```text
C:\Tia Projects\VersionControl\Schlenker\
|-- archives\       # optional official .zap19 archives
|-- manifests\      # immutable per-version metadata and hashes
|-- promotions\     # immutable current-version transition receipts
|-- snapshots\      # immutable offline recovery ZIP files
|-- sources\         # optional versioned source exports
`-- current.json     # mutable pointer to the approved current version
```

The external vault is local. An off-host backup, private remote, and restore
test must be verified separately before the vault is treated as disaster
recovery.

## Register the current baseline

Close TIA Portal first, then run:

```powershell
.\scripts\new-tia-project-version.ps1 `
    -VersionId v0013 `
    -LifecycleStatus approved `
    -SetCurrent
```

Preview without writing:

```powershell
.\scripts\new-tia-project-version.ps1 `
    -VersionId v0013 `
    -LifecycleStatus approved `
    -SetCurrent `
    -WhatIf
```

## Snapshot contract

The script:

- requires exactly one `.ap19` file at the project root;
- requires the version id to match the project filename, preventing a project
  from being registered under the wrong sequential version;
- refuses to run while TIA Portal is open;
- requires the vault to be outside the native project;
- never overwrites an existing version snapshot or manifest;
- snapshots the native project folders `AdditionalFiles`, `IM`, `src`,
  `System`, `UserFiles`, `Vci`, and `XRef`, plus the `.ap19` file;
- excludes project-local `Backups`, `CodexArchives`, `Logs`, and `TMP`;
- hashes every included file before and after snapshot creation and refuses to
  promote the version if the aggregate fingerprint changes;
- records SHA-256 hashes for the project file, snapshot, and any optional
  official `.zap19` archive;
- does not open TIA Portal and does not use online APIs.

An official `.zap19` archive remains the preferred restore artefact. A folder
snapshot is a secondary offline recovery copy and must be restored into a new
directory, opened offline with TIA Portal V19, compiled, and validated before
use.
