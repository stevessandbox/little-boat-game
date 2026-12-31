# Cursor and Grok storage investigation

Date: 2026-12-31 12:52:10
Mode: read-only SQLite inspection after Cursor and Grok exited.
No database, WAL, or SHM file was modified. No process was terminated by the script.

## Executive summary

Cursor `state.vscdb` is **26.845 GB** on disk
.
SQLite freelist unused space is **0.002 GB**.
Grok session databases occupy **25.359 GB** across **24** sessions.
The largest Grok session is `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` at **11.216 GB**.

Record values, prompts, and conversation text were not printed or stored in this report.

## Process shutdown results

Cursor.exe exited naturally before inspection. The Grok agent-host daemon, identified by command-line arguments, exited naturally before inspection. All checked database files opened exclusively for a read-only lock test. The script did not terminate any process and did not modify application data.

Inspector log: `D:\GitHubRepos\little-boat-game\docs\storage-investigation\inspect_20261231_124946.log`
Raw metrics JSON: `D:\GitHubRepos\little-boat-game\docs\storage-investigation\inspect_20261231_124946.json`

## Cursor findings

### `state.vscdb` structure

| Metric | Value |
|---|---:|
| File size | 26.845 GB |
| WAL size | 0 GB |
| Page size | 4096 |
| Page count | 7037240 |
| Allocated size | 26.845 GB |
| Freelist pages | 533 |
| Freelist size | 0.002 GB |
| Freelist percent | 0.008% |
| Journal mode | wal |

### Tables and indexes

`dbstat` was unavailable: OperationalError: no such table: dbstat

### Table `ItemTable`

Rows: **338**. Payload bytes: **0.002 GB**.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `workbench.experiments.statsigBootstrap` | 1 | 0.001 GB | 1.03 MB |
| `src.vs.platform.reactivestorage.browser.reactive…` | 1 | 0.001 GB | 0.74 MB |
| `iconThemeData` | 1 | 0.0 GB | 0.09 MB |
| `cursorai` | 8 | 0.0 GB | 0.06 MB |
| `browserAutomation.history` | 1 | 0.0 GB | 0.06 MB |
| `terminal.history.entries.commands` | 1 | 0.0 GB | 0.06 MB |
| `cursor.commands.globalCommands.classic` | 1 | 0.0 GB | 0.05 MB |
| `colorThemeData` | 1 | 0.0 GB | 0.02 MB |
| `__$__targetStorageMarker` | 1 | 0.0 GB | 0.02 MB |
| `cursor.commands.globalCommands.glass` | 1 | 0.0 GB | 0.01 MB |
| `secret` | 16 | 0.0 GB | 0.0 MB |
| `workspaceMetadata.entries` | 1 | 0.0 GB | 0.01 MB |
| `cursor` | 48 | 0.0 GB | 0.0 MB |
| `composer.thinkTime.turnEnds` | 1 | 0.0 GB | 0.0 MB |
| `cursorAuth` | 14 | 0.0 GB | 0.0 MB |
| `terminal.history.entries.dirs` | 1 | 0.0 GB | 0.0 MB |
| `anysphere.cursor-agent-host` | 1 | 0.0 GB | 0.0 MB |
| `vscjava.vscode-java-debug` | 1 | 0.0 GB | 0.0 MB |
| `memento` | 3 | 0.0 GB | 0.0 MB |
| `vscode.typescript-language-features` | 1 | 0.0 GB | 0.0 MB |

Largest records by stored byte length (keys only, no values):

| Size | Category | Key |
|---:|---|---|
| 1.03 MB | `workbench.experiments.statsigBootstrap` | `workbench.experiments.statsigBootstrap` |
| 0.74 MB | `src.vs.platform.reactivestorage.browser.reactive…` | `src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentSto…` |
| 0.09 MB | `iconThemeData` | `iconThemeData` |
| 0.06 MB | `cursorai` | `cursorai/serverConfig` |
| 0.06 MB | `browserAutomation.history` | `browserAutomation.history` |
| 0.06 MB | `terminal.history.entries.commands` | `terminal.history.entries.commands` |
| 0.05 MB | `cursor.commands.globalCommands.classic` | `cursor.commands.globalCommands.classic` |
| 0.02 MB | `colorThemeData` | `colorThemeData` |
| 0.02 MB | `__$__targetStorageMarker` | `__$__targetStorageMarker` |
| 0.01 MB | `cursor.commands.globalCommands.glass` | `cursor.commands.globalCommands.glass` |
| 0.01 MB | `workspaceMetadata.entries` | `workspaceMetadata.entries` |
| 0.0 MB | `composer.thinkTime.turnEnds` | `composer.thinkTime.turnEnds` |
| 0.0 MB | `terminal.history.entries.dirs` | `terminal.history.entries.dirs` |
| 0.0 MB | `anysphere.cursor-agent-host` | `anysphere.cursor-agent-host` |
| 0.0 MB | `vscjava.vscode-java-debug` | `vscjava.vscode-java-debug` |

The 10 largest records account for **96.66%** of this table payload.

### Table `composerHeaders`

Rows: **66**. Payload bytes: **0.0 GB**.

Largest records by stored byte length (keys only, no values):

| Size | Category | Key |
|---:|---|---|
| 0.0 MB | `08ee07ff-df91-4530-af3e-b836a5f8173e` | `08ee07ff-df91-4530-af3e-b836a5f8173e` |
| 0.0 MB | `68985089-6ca4-416b-9206-4f71cb46cec6` | `68985089-6ca4-416b-9206-4f71cb46cec6` |
| 0.0 MB | `f9fdb7b1-3859-474e-bf0b-53924e892019` | `f9fdb7b1-3859-474e-bf0b-53924e892019` |
| 0.0 MB | `3c56544b-a8f1-4a8e-ae3f-85a9106b527b` | `3c56544b-a8f1-4a8e-ae3f-85a9106b527b` |
| 0.0 MB | `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3` | `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3` |
| 0.0 MB | `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | `f05337fb-73e6-4fd0-8e6c-e737449c0de4` |
| 0.0 MB | `84bd248d-03b4-4f24-857a-8f534cd152b2` | `84bd248d-03b4-4f24-857a-8f534cd152b2` |
| 0.0 MB | `5a0c1434-2fb5-4d18-b311-e6dde8978448` | `5a0c1434-2fb5-4d18-b311-e6dde8978448` |
| 0.0 MB | `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` |
| 0.0 MB | `f7b303a9-d138-476d-970e-559cb4ef2e38` | `f7b303a9-d138-476d-970e-559cb4ef2e38` |
| 0.0 MB | `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` |
| 0.0 MB | `f28cac51-7e78-4553-a033-0b7a9390276c` | `f28cac51-7e78-4553-a033-0b7a9390276c` |
| 0.0 MB | `acbdc8bb-3b2d-411c-95b9-160bd1f4f051` | `acbdc8bb-3b2d-411c-95b9-160bd1f4f051` |
| 0.0 MB | `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` |
| 0.0 MB | `d149be08-5b68-49f9-bb34-09a94296a1aa` | `d149be08-5b68-49f9-bb34-09a94296a1aa` |

### Table `cursorDiskKV`

Rows: **590612**. Payload bytes: **26.349 GB**.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 377267 | 21.104 GB | 2.49 MB |
| `checkpointId` | 1851 | 2.878 GB | 6.24 MB |
| `bubbleId` | 188766 | 1.658 GB | 3.92 MB |
| `composerConvHeaders` | 732 | 0.098 GB | 0.16 MB |
| `codeBlockPartialInlineDiffFates` | 2663 | 0.012 GB | 0.18 MB |
| `ofsContent` | 3362 | 0.007 GB | 1.59 MB |
| `codeBlockDiff` | 283 | 0.006 GB | 0.07 MB |
| `composerData` | 92 | 0.005 GB | 2.18 MB |
| `composer.content.28229fb6e671bc9e63d8ea3c18be4b8…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.2c6fc7890647b32c997352adb834e5e…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.1dca44bf553b5fb40554cac8fabc7e8…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.0b6856d5ee1a886482d5adf08e3cc7b…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.104ed0e13632215159281716058030e…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.5bc0fa3de9728fe5a8f87afd9ceb2b1…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.d4726029d7f73b12e74f46ad50bc305…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.cf23566e5745b5b5aa8fb7016c3bf60…` | 1 | 0.0 GB | 0.49 MB |
| `inlineDiff` | 353 | 0.0 GB | 0.15 MB |
| `composer.content.6c053c3120c0a61e979f2dab3ebc0f7…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.9beff0db632d948d35a22270a86efd6…` | 1 | 0.0 GB | 0.49 MB |
| `composer.content.c8bb30a35ed6eb89c6ff639af9081a7…` | 1 | 0.0 GB | 0.49 MB |

Largest records by stored byte length (keys only, no values):

| Size | Category | Key |
|---:|---|---|
| 6.24 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:01f76e76-2a34-4efe-8b48-aecac81cb814` |
| 6.22 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:1bfa6061-2853-4c6d-ba72-b9818ef5cddf` |
| 5.98 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:792f422c-00b6-4e57-85d6-6b29799f6e17` |
| 5.97 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:181a3755-d242-4310-8fb1-194d663e89ff` |
| 5.91 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:a32a1ac9-98f7-43ca-a314-e0a395fbc477` |
| 5.91 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:661995c1-a70e-475a-ae94-52069d2fb276` |
| 5.9 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:ca543e92-33c4-425d-824a-35d0a24a6e7c` |
| 5.89 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:66eea58b-8aeb-46a5-88be-3153db25bcff` |
| 5.89 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:30482e07-16de-46ff-87b6-9702d0269b92` |
| 5.89 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:1d5f0642-a56c-4af5-999c-8d0cae0667ff` |
| 5.89 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:ef21e469-9cf7-4143-a1fe-d6ec847a8ca6` |
| 5.87 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:0e4086d5-e647-4345-b9fe-a6e44bd65113` |
| 5.84 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:e53e7433-3bba-474f-b018-9e74d2058662` |
| 5.81 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:5172b084-4d12-4d9e-9095-e51de71f4d51` |
| 5.75 MB | `checkpointId` | `checkpointId:a7f71a61-4f07-42ff-981d-d2a16fcd7ac9:6721a048-27b7-4df2-a42b-3a981781c3a0` |

The 10 largest records account for **0.22%** of this table payload.

### Table `remoteAgentHeaders`

Rows: **0**. Payload bytes: **0.0 GB**.

### Associated Cursor storage

| Location | Size |
|---|---:|
| Roaming Cursor folder | 27.756 GB |
| globalStorage | 27.058 GB |
| workspaceStorage | 0.253 GB |
| History | 0.028 GB |
| CachedData | 0.035 GB |

## Grok findings

Sessions inspected: **24**. Combined session folder size: **25.359 GB**.

| Session | Folder size | DB size | Pages | Freelist | Tables |
|---|---:|---:|---:|---:|---|
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | 11.216 GB | 11.2 GB | 2936094 | 30218 | ItemTable, cursorDiskKV |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | 7.792 GB | 7.792 GB | 2042713 | 2067 | ItemTable, cursorDiskKV |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | 2.013 GB | 2.013 GB | 527715 | 0 | ItemTable, cursorDiskKV |
| `f7b303a9-d138-476d-970e-559cb4ef2e38` | 1.391 GB | 1.391 GB | 364605 | 970 | ItemTable, cursorDiskKV |
| `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | 1.166 GB | 1.166 GB | 305705 | 0 | ItemTable, cursorDiskKV |
| `84bd248d-03b4-4f24-857a-8f534cd152b2` | 0.612 GB | 0.612 GB | 160440 | 16 | ItemTable, cursorDiskKV |
| `f28cac51-7e78-4553-a033-0b7a9390276c` | 0.491 GB | 0.491 GB | 128704 | 2367 | ItemTable, cursorDiskKV |
| `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 0.446 GB | 0.446 GB | 116993 | 906 | ItemTable, cursorDiskKV |
| `ce4824b6-1eed-468a-997d-b6067a24fc87` | 0.124 GB | 0.124 GB | 32465 | 272 | ItemTable, cursorDiskKV |
| `3aae64ef-37a8-4ca9-b853-b982c417a940` | 0.039 GB | 0.035 GB | 9286 | 147 | ItemTable, cursorDiskKV |
| `d149be08-5b68-49f9-bb34-09a94296a1aa` | 0.022 GB | 0.022 GB | 5732 | 65 | ItemTable, cursorDiskKV |
| `bdadb329-ac30-44ca-b14f-33a89f25f186` | 0.013 GB | 0.009 GB | 2397 | 37 | ItemTable, cursorDiskKV |
| `4a981080-6f31-4b54-b531-089b82dd71ad` | 0.007 GB | 0.003 GB | 936 | 28 | ItemTable, cursorDiskKV |
| `acbdc8bb-3b2d-411c-95b9-160bd1f4f051` | 0.006 GB | 0.002 GB | 831 | 0 | ItemTable, cursorDiskKV |
| `489a1fb1-76ca-4292-8a73-34806dff32e7` | 0.005 GB | 0.005 GB | 1403 | 17 | ItemTable, cursorDiskKV |
| `2c76031f-00ad-4fb7-8127-516fe2e01876` | 0.004 GB | 0.004 GB | 926 | 19 | ItemTable, cursorDiskKV |
| `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3` | 0.002 GB | 0.002 GB | 489 | 41 | ItemTable, cursorDiskKV |
| `8695e1b4-1857-407b-9642-dd595009b92e` | 0.002 GB | 0.002 GB | 433 | 14 | ItemTable, cursorDiskKV |
| `08ee07ff-df91-4530-af3e-b836a5f8173e` | 0.002 GB | 0.002 GB | 401 | 47 | ItemTable, cursorDiskKV |
| `f9fdb7b1-3859-474e-bf0b-53924e892019` | 0.001 GB | 0.001 GB | 392 | 49 | ItemTable, cursorDiskKV |
| `68985089-6ca4-416b-9206-4f71cb46cec6` | 0.001 GB | 0.001 GB | 377 | 52 | ItemTable, cursorDiskKV |
| `dc74007c-2d45-47d8-b650-7344aa7da646` | 0.001 GB | 0.001 GB | 373 | 8 | ItemTable, cursorDiskKV |
| `3c56544b-a8f1-4a8e-ae3f-85a9106b527b` | 0.001 GB | 0.001 GB | 356 | 54 | ItemTable, cursorDiskKV |
| `d1775ffa-5969-434a-b901-03f8401778be` | 0.0 GB | 0.0 GB | 8 | 0 | ItemTable, cursorDiskKV |

### Session `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48`

Page size 4096, page count 2936094, allocated 11.2 GB, freelist 30218 pages (0.115 GB). WAL 0.016 GB.

Table `ItemTable`: 1516 rows, payload 0.01 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 1516 | 0.01 GB | 0.15 MB |

Largest records (keys/ids only):

- 0.15 MB — `agentHost:checkpoints:000000000425:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.15 MB — `agentHost:checkpoints:000000000424:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000421:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000418:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000417:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000416:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000403:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`
- 0.14 MB — `agentHost:checkpoints:000000000394:758bde8fb5535f7837128f17279fbdffcfe19c6d7b1a5…`

Top 10 records share: 14.15% of table payload.

Table `cursorDiskKV`: 176723 rows, payload 10.961 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 126352 | 10.959 GB | 2.49 MB |
| `agentHost` | 50371 | 0.003 GB | 0.0 MB |

Largest records (keys/ids only):

- 2.49 MB — `agentKv:blob:5363d99e120c83d2514db710065e1c740aae47994dd8f7e3f9d9b44fd7548f03`
- 2.17 MB — `agentKv:blob:f84531e396989489859a1611a018e51bc88b2611e68750068c5fc3eb4655af70`
- 2.03 MB — `agentKv:blob:043eabf2a6bdc635252e21c7709f9e446a8771fee879838b88abb48a53bfb4cf`
- 1.45 MB — `agentKv:blob:58192fce5c628a8843b8b211d468a9c4e26b24a8d9a1e63be0ebe16596229aaf`
- 1.32 MB — `agentKv:blob:c194bcc03a2f9a827b0846ed47580e7e9b866ec628cbdcd98e63d23e1b6c11ad`
- 1.32 MB — `agentKv:blob:61b6e6d2d3c65663d108c1da6c13eb927023584c41a6717bb08a7af9cf40eb64`
- 1.32 MB — `agentKv:blob:40173fd82683b25ee98ab221da91093400913b895a04cb9f7b1fe9cfc63653ef`
- 1.31 MB — `agentKv:blob:865a1c3f9a1f3a421ce5cae15a1fa701048890c8557082835b2ef4998b99023a`

Top 10 records share: 0.14% of table payload.

### Session `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9`

Page size 4096, page count 2042713, allocated 7.792 GB, freelist 2067 pages (0.008 GB). WAL 0.0 GB.

Table `ItemTable`: 1667 rows, payload 0.214 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 1667 | 0.214 GB | 1.63 MB |

Largest records (keys/ids only):

- 1.63 MB — `agentHost:checkpoints:000000000832:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.62 MB — `agentHost:checkpoints:000000000831:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.62 MB — `agentHost:checkpoints:000000000829:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.62 MB — `agentHost:checkpoints:000000000827:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.61 MB — `agentHost:checkpoints:000000000821:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.61 MB — `agentHost:checkpoints:000000000811:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.61 MB — `agentHost:checkpoints:000000000813:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.61 MB — `agentHost:checkpoints:000000000810:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`

Top 10 records share: 7.37% of table payload.

Table `cursorDiskKV`: 228401 rows, payload 7.442 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 163084 | 7.438 GB | 2.2 MB |
| `agentHost` | 65317 | 0.004 GB | 0.0 MB |

Largest records (keys/ids only):

- 2.2 MB — `agentKv:blob:2dfd20a3c8820c7ca21fac3129df0dd97908c6661c50a32ba037227df5d1ae5a`
- 2.15 MB — `agentKv:blob:4d6f41556a47ab67158fd6aaf84eb6f801664a7e6ce2774620d9deb789418f0f`
- 2.15 MB — `agentKv:blob:902f287f537d6af1b37699d2eff561acacc426395369d90c6d78f918ef5fc88c`
- 2.12 MB — `agentKv:blob:cbe01307b09b26dbb99750723aaa1fa60ef5683c781a1f0e0b6f0c39e05297f1`
- 2.1 MB — `agentKv:blob:683530c04ee0adcf95b708b7472c9aa05df38ce60e02a65a56ae50ac48aeee72`
- 2.1 MB — `agentKv:blob:dc2c2e501f58df37f4a3aa9d62396673aad2c04bc47531eecb3dacef9f590dc9`
- 2.1 MB — `agentKv:blob:7c6f15a425dd633339fb9f7f7123b21b54ff09603559f88f61a8c54aa13211c9`
- 2.0 MB — `agentKv:blob:90e21ee6259ad86290097830780e827953ed4c0660a218c3d76908a97bf2367d`

Top 10 records share: 0.27% of table payload.

### Session `5a0c1434-2fb5-4d18-b311-e6dde8978448`

Page size 4096, page count 527715, allocated 2.013 GB, freelist 0 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 475 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 475 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:legacyMigration`
- 0.0 MB — `agentHost:anchor:fe94087d7076704ae1e079eaab7df4b1f770a18d7a5b9019ff59a3dbcdbd80c7`
- 0.0 MB — `agentHost:anchor:fde2068373f2f94dd5463d49cc75f79763710b4c1eb9b9973024ba06759f0e4e`
- 0.0 MB — `agentHost:anchor:fcf2d395ca093cf931170e3c6eebcc0452ffd8c2f5a2e9c02877f6af903fa6b6`
- 0.0 MB — `agentHost:anchor:fc0339d0e5119cafd07a4981084f5a154244b83d155316d912eb13dd47060ad8`
- 0.0 MB — `agentHost:anchor:fb553757154a1176060241a1f5693e007481de9ffbf9a11af31776cea0085fc1`
- 0.0 MB — `agentHost:anchor:fb2760cd110de2d99225d817cd10ded349f4b9ee7dbffb2ee139c3f022f9b900`

Top 10 records share: 2.56% of table payload.

Table `cursorDiskKV`: 94678 rows, payload 1.965 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 66327 | 1.963 GB | 2.2 MB |
| `agentHost` | 28351 | 0.002 GB | 0.0 MB |

Largest records (keys/ids only):

- 2.2 MB — `agentKv:blob:2dfd20a3c8820c7ca21fac3129df0dd97908c6661c50a32ba037227df5d1ae5a`
- 2.15 MB — `agentKv:blob:4d6f41556a47ab67158fd6aaf84eb6f801664a7e6ce2774620d9deb789418f0f`
- 2.15 MB — `agentKv:blob:902f287f537d6af1b37699d2eff561acacc426395369d90c6d78f918ef5fc88c`
- 2.1 MB — `agentKv:blob:683530c04ee0adcf95b708b7472c9aa05df38ce60e02a65a56ae50ac48aeee72`
- 2.1 MB — `agentKv:blob:7c6f15a425dd633339fb9f7f7123b21b54ff09603559f88f61a8c54aa13211c9`
- 2.0 MB — `agentKv:blob:90e21ee6259ad86290097830780e827953ed4c0660a218c3d76908a97bf2367d`
- 2.0 MB — `agentKv:blob:1abc708c6039bb521de7b66eba732dfe6c7601c9ec569f8c4dbd419838cffd5a`
- 2.0 MB — `agentKv:blob:4ae21fdead7cb650c79716bff6f7879daac8a0b1fea027e62eb0ad903a38d6ca`

Top 10 records share: 0.95% of table payload.

### Session `f7b303a9-d138-476d-970e-559cb4ef2e38`

Page size 4096, page count 364605, allocated 1.391 GB, freelist 970 pages (0.004 GB). WAL 0.0 GB.

Table `ItemTable`: 426 rows, payload 0.008 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 426 | 0.008 GB | 1.67 MB |

Largest records (keys/ids only):

- 1.67 MB — `agentHost:checkpoints:000000000017:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.67 MB — `agentHost:checkpoints:000000000012:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.16 MB — `agentHost:checkpoints:000000000082:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`
- 0.16 MB — `agentHost:checkpoints:000000000081:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`
- 0.16 MB — `agentHost:checkpoints:000000000080:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`
- 0.16 MB — `agentHost:checkpoints:000000000079:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`
- 0.16 MB — `agentHost:checkpoints:000000000078:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`
- 0.16 MB — `agentHost:checkpoints:000000000077:70f2e55a7e18605d4e811a72a2b12bafa679d4c16d1fa…`

Top 10 records share: 54.81% of table payload.

Table `cursorDiskKV`: 24129 rows, payload 1.363 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 18854 | 1.362 GB | 1.59 MB |
| `agentHost` | 5275 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 1.59 MB — `agentKv:blob:4fe9a3552bd82356b39bd728cc921c29d0e397d0f6e6a2462495259008459ecf`
- 1.59 MB — `agentKv:blob:3b5e9f160a730388e1787f586c82215efed7c7f019ded9975ee3739738992c4c`
- 1.59 MB — `agentKv:blob:585911c444bb20ee683bbdebff40d92d234a775c834d4554646c3b8034c309bd`
- 1.32 MB — `agentKv:blob:69386e4e4c4cb04647f9988d242e51ad425d712cea967ff15d94dd05d6296c62`
- 1.32 MB — `agentKv:blob:7da08802aae3cf8b54d1db4a488b34f5f10be90e999bb0a1bccf459a7a715821`
- 1.31 MB — `agentKv:blob:ccc5be7538d5a551ef423127cc9f1435dae5864883573d2ae858a4a861dbd530`
- 1.3 MB — `agentKv:blob:c1cae800fdb42be93c3ef8d8a8ec5574720b79fb4762db5cfb3e126602247a2a`
- 1.28 MB — `agentKv:blob:0ae4bf87342a20d6178d32621a5ce1915823963592f7988a3a51d972f2ae3bd5`

Top 10 records share: 0.99% of table payload.

### Session `f05337fb-73e6-4fd0-8e6c-e737449c0de4`

Page size 4096, page count 305705, allocated 1.166 GB, freelist 0 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 331 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 331 | 0.001 GB | 0.11 MB |

Largest records (keys/ids only):

- 0.11 MB — `agentHost:checkpoints:000000000007:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.11 MB — `agentHost:checkpoints:000000000006:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.11 MB — `agentHost:checkpoints:000000000005:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.1 MB — `agentHost:checkpoints:000000000004:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.1 MB — `agentHost:checkpoints:000000000003:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.09 MB — `agentHost:checkpoints:000000000002:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.02 MB — `agentHost:checkpoints:000000000007:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.02 MB — `agentHost:checkpoints:000000000006:78bf563a277b2a1455ab724cac59f25777e3503821a02…`

Top 10 records share: 65.97% of table payload.

Table `cursorDiskKV`: 39621 rows, payload 1.144 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 27865 | 1.143 GB | 2.15 MB |
| `agentHost` | 11756 | 0.001 GB | 0.0 MB |

Largest records (keys/ids only):

- 2.15 MB — `agentKv:blob:902f287f537d6af1b37699d2eff561acacc426395369d90c6d78f918ef5fc88c`
- 2.0 MB — `agentKv:blob:90e21ee6259ad86290097830780e827953ed4c0660a218c3d76908a97bf2367d`
- 1.04 MB — `agentKv:blob:dfb8f7e7680616d0f8ff05d580a1531d7a0cdcb3245a186dd5b96e835a3367bb`
- 1.04 MB — `agentKv:blob:fe379c28231afe3358ca2f6f3bee14af515c928cf4e6e1a6597e388b0a9bb6d1`
- 1.04 MB — `agentKv:blob:fdd76e2cf3c16a16656ed569353535fd1e18eb796b63cc73e8da908a41896767`
- 1.04 MB — `agentKv:blob:9c5c2c39a2553d349310f3b97583ef97ae3df0ef99293f2292ca20dd5144b349`
- 1.04 MB — `agentKv:blob:7bd1a18f21d3e7fc70b5d1333ea605ca2b3b306ee39f416deda37aad3a345afc`
- 1.04 MB — `agentKv:blob:aec8420e91cff377a23b1386ed32d4c71ae89cf248a3c56b1595d2cc61f17731`

Top 10 records share: 1.06% of table payload.

### Session `84bd248d-03b4-4f24-857a-8f534cd152b2`

Page size 4096, page count 160440, allocated 0.612 GB, freelist 16 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 166 rows, payload 0.019 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 166 | 0.019 GB | 1.67 MB |

Largest records (keys/ids only):

- 1.67 MB — `agentHost:checkpoints:000000000061:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.67 MB — `agentHost:checkpoints:000000000068:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.67 MB — `agentHost:checkpoints:000000000054:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.66 MB — `agentHost:checkpoints:000000000028:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.66 MB — `agentHost:checkpoints:000000000022:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.65 MB — `agentHost:checkpoints:000000000015:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.64 MB — `agentHost:checkpoints:000000000013:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.63 MB — `agentHost:checkpoints:000000000010:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`

Top 10 records share: 85.0% of table payload.

Table `cursorDiskKV`: 19960 rows, payload 0.581 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 14353 | 0.581 GB | 1.59 MB |
| `agentHost` | 5607 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 1.59 MB — `agentKv:blob:ca4f4367acec97a7040c856fae79e9d639060ddb4e873a3fb6d8d2eca7005918`
- 1.59 MB — `agentKv:blob:4c8eb1f5086a787758c1f4b44e8a46043022b0f32cb9324c86ce34d1bbee2302`
- 1.59 MB — `agentKv:blob:3ed8251684baaa6533697fefac8a0082139ad4e5d702eb448af2c44be768cc74`
- 1.59 MB — `agentKv:blob:07f9ddcf9b7f325f888a41707594c06f3b0aec7062749bac50b51466a7ad07a1`
- 1.59 MB — `agentKv:blob:d5b0b2aecab12bb831c51090c54f58728f1e7016c8b363cf7b311d89b3a18fe8`
- 1.59 MB — `agentKv:blob:585911c444bb20ee683bbdebff40d92d234a775c834d4554646c3b8034c309bd`
- 1.59 MB — `agentKv:blob:08381151eb1aa85b85418f747b72d3b2324c00881d4bf63cc9e40ad5ba3b04ec`
- 1.59 MB — `agentKv:blob:c4017697ee37351033e39e6f8cfb0b554119504b4e17f3fa0c0b28d09368c7c4`

Top 10 records share: 2.67% of table payload.

### Session `f28cac51-7e78-4553-a033-0b7a9390276c`

Page size 4096, page count 128704, allocated 0.491 GB, freelist 2367 pages (0.009 GB). WAL 0.0 GB.

Table `ItemTable`: 423 rows, payload 0.002 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 423 | 0.002 GB | 0.08 MB |

Largest records (keys/ids only):

- 0.08 MB — `agentHost:checkpoints:000000000043:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.07 MB — `agentHost:checkpoints:000000000038:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.07 MB — `agentHost:checkpoints:000000000036:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.06 MB — `agentHost:checkpoints:000000000030:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.06 MB — `agentHost:checkpoints:000000000028:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.05 MB — `agentHost:checkpoints:000000000026:16fc054e62673e4d1a88aa6ca47bde7b21420531c4485…`
- 0.05 MB — `agentHost:checkpoints:000000000043:2b46a0ad4ce2d446026fae309e38f7d3113649e4a837e…`
- 0.05 MB — `agentHost:checkpoints:000000000038:2b46a0ad4ce2d446026fae309e38f7d3113649e4a837e…`

Top 10 records share: 22.86% of table payload.

Table `cursorDiskKV`: 25884 rows, payload 0.464 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 18854 | 0.464 GB | 1.08 MB |
| `agentHost` | 7030 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 1.08 MB — `agentKv:blob:894b285237ffaf2c7dd4de279d4cac79d85ea34c4ebeee922badbbdb9f1321bb`
- 1.07 MB — `agentKv:blob:3c927355150e29a9b810d49018aa219fcb735747424534baa87f82f68dfbe666`
- 1.05 MB — `agentKv:blob:b10014c191a34177a5e1c13cfd91e9668bab3005ddee80dc159a0e0e277ba54b`
- 1.02 MB — `agentKv:blob:81a9689663639c4c30409384b7efb58e704988b498e44ae5b9e7b605ff4ddabd`
- 0.98 MB — `agentKv:blob:0c17a2f6fe6942db9af73b57f520a6bb75bf64ba3bdd667834ad738ab2627901`
- 0.98 MB — `agentKv:blob:45b6675bac8f4c0d15e25dab0ad324edf67e23f35997d58255c2d56c93e14655`
- 0.94 MB — `agentKv:blob:55884eef5aa0a14a94c80715594ebdb950cdd48395c89e2761ae6a98663d17f0`
- 0.94 MB — `agentKv:blob:904c810bcdf092cf23701e3c3c00dcb324cff256668638dab081613ed221fec2`

Top 10 records share: 2.09% of table payload.

### Session `3397c274-1ecb-4fd6-b74b-c5e50e2780fa`

Page size 4096, page count 116993, allocated 0.446 GB, freelist 906 pages (0.003 GB). WAL 0.0 GB.

Table `ItemTable`: 188 rows, payload 0.006 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 188 | 0.006 GB | 1.67 MB |

Largest records (keys/ids only):

- 1.67 MB — `agentHost:checkpoints:000000000017:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 1.67 MB — `agentHost:checkpoints:000000000012:eab55753926a9d7ea18c6caa6dd105ac3736bbb3319bc…`
- 0.12 MB — `agentHost:checkpoints:000000000035:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.12 MB — `agentHost:checkpoints:000000000022:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.12 MB — `agentHost:checkpoints:000000000017:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.12 MB — `agentHost:checkpoints:000000000015:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.12 MB — `agentHost:checkpoints:000000000012:78bf563a277b2a1455ab724cac59f25777e3503821a02…`
- 0.04 MB — `agentHost:checkpoints:000000000035:65cf2289ead9ca8c13a2c61ee4366fb123e53398bbb17…`

Top 10 records share: 70.76% of table payload.

Table `cursorDiskKV`: 10680 rows, payload 0.43 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 7811 | 0.43 GB | 1.59 MB |
| `agentHost` | 2869 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 1.59 MB — `agentKv:blob:d584c217b951c295f6628803ab5d06a00dff3a546bfed8aa7e564b9903b2979e`
- 1.59 MB — `agentKv:blob:d36e23c5723369a314043bdda37144fd289f1331e98bd7e17febe911c57850be`
- 1.59 MB — `agentKv:blob:614428a52ce6cc2529f11888745bf1f31eb3302e67414e3eede25975bb05757c`
- 1.59 MB — `agentKv:blob:59cb4fade2d3b721db3ec7bd8daa8be9a2ee22b0bdef57ca9c15c1f467d71899`
- 1.59 MB — `agentKv:blob:4fe9a3552bd82356b39bd728cc921c29d0e397d0f6e6a2462495259008459ecf`
- 1.59 MB — `agentKv:blob:1fcb3550d72200a314987f7ce59eb2cf97588aea06e50df9030b6647428b3c51`
- 1.59 MB — `agentKv:blob:e28a4bd56c772875412f1b725e953978ac0fda1968b9c1533920099f02b939c5`
- 1.59 MB — `agentKv:blob:34b5d84c5a36eb304b0a9bf0d7b62856a06e0c2745ab4350c217e854cf8b3207`

Top 10 records share: 3.61% of table payload.

### Session `ce4824b6-1eed-468a-997d-b6067a24fc87`

Page size 4096, page count 32465, allocated 0.124 GB, freelist 272 pages (0.001 GB). WAL 0.0 GB.

Table `ItemTable`: 161 rows, payload 0.002 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 161 | 0.002 GB | 0.04 MB |

Largest records (keys/ids only):

- 0.04 MB — `agentHost:checkpoints:000000000040:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000036:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000035:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000026:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000025:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000027:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.04 MB — `agentHost:checkpoints:000000000017:da3e08fecd99e39e96d5dd542711015f6d8d731a02560…`
- 0.03 MB — `agentHost:checkpoints:000000000011:95b26d6799042081bfe25306675cdf6f61c10fb8e9c80…`

Top 10 records share: 22.72% of table payload.

Table `cursorDiskKV`: 6733 rows, payload 0.117 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 5043 | 0.117 GB | 1.28 MB |
| `agentHost` | 1690 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 1.28 MB — `agentKv:blob:fd0c2ce5dfb1215864f25cfdb0cd32659b315f9abb3d7e1fc531e455473ea10b`
- 1.23 MB — `agentKv:blob:659bda79cf23921dff16ff26339ebf5f4c4dd8cfab5266536fe66fb3840bc32a`
- 1.23 MB — `agentKv:blob:2e3293444a4edda283b3e44c7efe1cc3dba1097422383feca8122bae326e6acb`
- 1.23 MB — `agentKv:blob:f0ea4750662b08a5f5395769e6aa6d681c5bf370dcb2195b8459cf11690431c4`
- 1.22 MB — `agentKv:blob:e1aca5e23c99bb153c0464e8bde19969ea7ef049f1c74eec0248617a2c95a408`
- 1.22 MB — `agentKv:blob:23aca3915085c0e033991f7f93a7720e821ec8131b493142c6afccc2dfa80081`
- 1.22 MB — `agentKv:blob:ab7027f76cb1118aecec7773cf7117225abe7f9c0d9cf2bd15b570dbb5aaa98e`
- 1.19 MB — `agentKv:blob:8712f9dc0ba62b500136223d7c1a3d547034531e3d6ee6631d73f5c5dd4b3014`

Top 10 records share: 10.16% of table payload.

### Session `3aae64ef-37a8-4ca9-b853-b982c417a940`

Page size 4096, page count 9286, allocated 0.035 GB, freelist 147 pages (0.001 GB). WAL 0.004 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 835 rows, payload 0.034 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 589 | 0.034 GB | 0.79 MB |
| `agentHost` | 246 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.79 MB — `agentKv:blob:136f4263913923842c67ed42625d3959e29b52b51ea9dc438f4db086d56ec689`
- 0.64 MB — `agentKv:blob:0d990546851fd04a125a50fe0554f8e803922401a9860cb9d50c75762f8023ea`
- 0.64 MB — `agentKv:blob:784cbd2c0a9dc30d26efd1c792b1f24f84044e22bf7a7ec76d9a3bc65f1b9d5f`
- 0.64 MB — `agentKv:blob:7f8522efb6e7fbb3d7043d557e182967daccc6a2065186958088111c8690acb7`
- 0.63 MB — `agentKv:blob:1722c599b4ee6f408d1af253d9fba826334aa717ec0954e1a948546787daad21`
- 0.62 MB — `agentKv:blob:478b568e61b67c032396410d5608ecfcb0986da2a6a3a216019a3f750ab6f1d1`
- 0.62 MB — `agentKv:blob:36cc2955417787607e35d00c8a56f102f48e6f49548f5f413a164d7c3be2883f`
- 0.6 MB — `agentKv:blob:3e2f59bfd278e611036a5fb6d34313428c2c9f7e64dcfdc03b8b02422c2a1c75`

Top 10 records share: 18.11% of table payload.

### Session `d149be08-5b68-49f9-bb34-09a94296a1aa`

Page size 4096, page count 5732, allocated 0.022 GB, freelist 65 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 32 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 32 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:checkpoints:000000000009:a4cef885f6fa002ecd18b334121db013553b76cf4d6ac…`
- 0.0 MB — `agentHost:checkpoints:000000000007:29dacce8dac0bb371ce827a9c3a7db72e4ae181fc55b7…`
- 0.0 MB — `agentHost:checkpoints:000000000007:27af96957e828c9f68da2a47a6a48d1a298ec96b197ac…`
- 0.0 MB — `agentHost:checkpoints:000000000007:14d1b8d94139256fb2efc2b727a801eff8d7e1bec66e5…`
- 0.0 MB — `agentHost:checkpoints:000000000009:be1435ebd7020f5859dbb8250c79c9de926ec85830c46…`
- 0.0 MB — `agentHost:checkpoints:000000000007:dbead23757347de9b67f2bdd1c211004553ecc9593539…`
- 0.0 MB — `agentHost:checkpoints:000000000006:7eb01535b99eec28ec5353d13ec686031275460503a91…`

Top 10 records share: 35.62% of table payload.

Table `cursorDiskKV`: 1792 rows, payload 0.021 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 1331 | 0.021 GB | 0.33 MB |
| `agentHost` | 461 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.33 MB — `agentKv:blob:898171db1558d26712959c7f17199cf0bc7403f6a0238467209b17e9a6f14317`
- 0.33 MB — `agentKv:blob:5cbda73f7b7ce819d94a2c3142d0c19171230f8b93377254dba866d1f6247ce0`
- 0.29 MB — `agentKv:blob:13cbdff62f105ece720bb222edd0f58a51634dffb2e3d8f1c4fc16ca50a7a942`
- 0.29 MB — `agentKv:blob:15242f4f8267d214c56e17e9153e1835b2c3bce42aeb5999c9284d5bfaf3178e`
- 0.28 MB — `agentKv:blob:fb798ce115fedfc7ab738885b348aff2c3d8e37ede1855ec05c43b964c68149b`
- 0.28 MB — `agentKv:blob:abaae91231c809d06bca767c9be64e6af64de3a4beb981b272d04285fe89e0f5`
- 0.28 MB — `agentKv:blob:18b18192aaeceafb89281b46f01ab4de26fdc8f627cb33c49daef842f014a202`
- 0.27 MB — `agentKv:blob:f50e95098087d4372d7e3ade12d28ae954bee2849607242a239227537b0784f9`

Top 10 records share: 13.63% of table payload.

### Session `bdadb329-ac30-44ca-b14f-33a89f25f186`

Page size 4096, page count 2397, allocated 0.009 GB, freelist 37 pages (0.0 GB). WAL 0.004 GB.

Table `ItemTable`: 5 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 5 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:checkpoints:000000000000:bd1ee96e87725d99084e6671752078d48d8afcf27aaee…`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 678 rows, payload 0.009 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 496 | 0.009 GB | 0.59 MB |
| `agentHost` | 182 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.59 MB — `agentKv:blob:50c3daf0431fd491a58fee01b060e065466fe9ce348dc975c67516aab514567b`
- 0.59 MB — `agentKv:blob:e8a7d343baa80b9de0cf368d7fe6e96f2d15977f0ef525c7379bc50a5cb099ca`
- 0.59 MB — `agentKv:blob:c983bdfbb54037a92c6724da24f4f628844076dec3844a7cc5c94c60b27f8154`
- 0.48 MB — `agentKv:blob:6a2c2446963f85ee9a67734338c9d88f75607a18ef811aae571cbe4a14030456`
- 0.48 MB — `agentKv:blob:0137ae2aaea32e8144370497ba87ba63fc022bd8ae8c8376f957e5763865a984`
- 0.44 MB — `agentKv:blob:2856d5ce99df57466a19836ce0c66126ada5faabc273552c860aec80d2e4b0bf`
- 0.44 MB — `agentKv:blob:3a8e67682425050127c975208d4445e018e846f59132ea417498d01d0f720a15`
- 0.44 MB — `agentKv:blob:e568c72752ba2128af7e5fc78c9788f35b12750190db44adb53be2861030a400`

Top 10 records share: 54.01% of table payload.

### Session `4a981080-6f31-4b54-b531-089b82dd71ad`

Page size 4096, page count 936, allocated 0.004 GB, freelist 28 pages (0.0 GB). WAL 0.004 GB.

Table `ItemTable`: 7 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 7 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:checkpoints:000000000002:edc1560c12ec8b32fb55982a05cd1ae363e4d9c9789cd…`
- 0.0 MB — `agentHost:checkpoints:000000000002:89a51aed4380f42cdd01b76749341997eb43ad04da882…`
- 0.0 MB — `agentHost:checkpoints:000000000000:a4dfe65f7a025c3736662e827bd6dc68555f272d226c4…`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 391 rows, payload 0.003 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 291 | 0.003 GB | 0.09 MB |
| `agentHost` | 100 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.09 MB — `agentKv:blob:cc2f93681a62d9b2e17cae071bb35350feff560f50a1e7e69d6747daa5820f63`
- 0.08 MB — `agentKv:blob:2eb220250496aae74cf0881c812d1c44686c161f77bc53880d5d99d338af6e1c`
- 0.07 MB — `agentKv:blob:d1595c66a84b58ae626aa09b0215909b18018ee4ed80293d9ea0ebe30568bfe0`
- 0.07 MB — `agentKv:blob:0d70e8a4f42c7d3ed8726a7c592c94ba1942744f1c6cc7e3382222100ee096ca`
- 0.06 MB — `agentKv:blob:e4bceae68297c4b02a0d291c79d8194bbcfdf0d0d90afc3957768c136f3a2763`
- 0.06 MB — `agentKv:blob:7de747ea8a0dc660ff6e50d7c20446ea7cb91a63da5a25a6c514a4d3b3a159d7`
- 0.06 MB — `agentKv:blob:3f719168cff255c4aff634d347d8a8006cb1554ffd61ddf5843a906ad7b1bdf4`
- 0.06 MB — `agentKv:blob:7cb224bca87334a5bb53c910688eeeb7ae90c5aab05973b97075d6d2c25dfcb5`

Top 10 records share: 19.34% of table payload.

### Session `acbdc8bb-3b2d-411c-95b9-160bd1f4f051`

Page size 4096, page count 831, allocated 0.003 GB, freelist 0 pages (0.0 GB). WAL 0.004 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 308 rows, payload 0.003 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 231 | 0.003 GB | 0.85 MB |
| `agentHost` | 77 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.85 MB — `agentKv:blob:49b9d9b1883830972b6277d4b575f0b38d3df5e37a994d41b3384b828e8d0f81`
- 0.63 MB — `agentKv:blob:374bbb5ae51bd6c5c3144a056a4c3a2e9fed9ee26af8724604c2c04f088c28d8`
- 0.17 MB — `agentKv:blob:c1952a3f908350065eb5645fc38803c0c14186dcc8bed648636ffdb66a4a5b92`
- 0.14 MB — `agentKv:blob:970e4a948a445be632ca294a9aad3f528f295aa550c03311a5e8fbfbaf07b358`
- 0.05 MB — `agentKv:blob:026cdc19745e0448dfbf46d8d959d0ffbc4f74fecd235a2cc94df4edca485198`
- 0.04 MB — `agentKv:blob:b43eba2b0c90097a533f8f8ac8cc720201539723bdc812bcf2c3230e6b90183b`
- 0.03 MB — `agentKv:blob:bec9cc26ab5b3c495dc790253eb4f4c919d0aa3ecae557ae7ed5049ff209971d`
- 0.03 MB — `agentKv:blob:3d3924e7a18e0080708de9fe2f33f80243d0408858298f70e2151a6d3423344e`

Top 10 records share: 65.65% of table payload.

### Session `489a1fb1-76ca-4292-8a73-34806dff32e7`

Page size 4096, page count 1403, allocated 0.005 GB, freelist 17 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 9 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 9 | 0.0 GB | 0.01 MB |

Largest records (keys/ids only):

- 0.01 MB — `agentHost:checkpoints:000000000008:43b2093f6338552b38da588ca8c828295f70c8fd1bea6…`
- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:checkpoints:000000000007:c5803182a6603906cddd2a6df1c646d24cf5a9c1d9593…`
- 0.0 MB — `agentHost:checkpoints:000000000006:43b2093f6338552b38da588ca8c828295f70c8fd1bea6…`
- 0.0 MB — `agentHost:checkpoints:000000000006:169d6e9bda24fbf37b7a22bc672d06db2f5686f68169a…`
- 0.0 MB — `agentHost:checkpoints:000000000007:d0b78d0cf9344f3cbcddb2250c6bb0c9e9a75d2d2b84c…`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 825 rows, payload 0.005 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 597 | 0.005 GB | 0.16 MB |
| `agentHost` | 228 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.16 MB — `agentKv:blob:8bdc8b1143ab5f1d3bd912e78184a329f2f071471a6de996b0518101f237ff79`
- 0.14 MB — `agentKv:blob:29aee425717bb972fc99fd868ba6b1377a79a9b05814d07fba94bad86569b457`
- 0.13 MB — `agentKv:blob:87378ef4ef62ef8bf4ab9255cfb2a7387fbfbb07989fcc81897387ac5385c30c`
- 0.12 MB — `agentKv:blob:d55b983342871faebd3679d276dcdbd5b624dda8ec08dee9c85a20382bde9b78`
- 0.12 MB — `agentKv:blob:74d27c3be985d3b25716bce33d5d131b3e4d78691d04285cbc4b598c30c339fe`
- 0.12 MB — `agentKv:blob:3913a22ab526bb59a2102c18af324eb45b95da04d2602955b03660625098874d`
- 0.11 MB — `agentKv:blob:d08579aea7472c2f9d8ab0ceaf55ffd8fe0970779aa7fc054db5d24ae5cf5eda`
- 0.1 MB — `agentKv:blob:e7330bbe95b4b74067b87673dcb22c22e3aad2ec2ca77ec7267f7fe21d932fb9`

Top 10 records share: 24.06% of table payload.

### Session `2c76031f-00ad-4fb7-8127-516fe2e01876`

Page size 4096, page count 926, allocated 0.004 GB, freelist 19 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:checkpoints:000000000001:9e5eb3153afbae60899bb87bca23180b9087ca69e2959…`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 394 rows, payload 0.003 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 284 | 0.003 GB | 0.14 MB |
| `agentHost` | 110 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.14 MB — `agentKv:blob:07f1c8ef55da8e8120114f71ef2e2af3da65b5e7e86ca9c5694a5c205238e8db`
- 0.12 MB — `agentKv:blob:870251a632ca92ff4eeb99d4dc459802f4026a45814b31530071a7500ed7095e`
- 0.12 MB — `agentKv:blob:f352e4e8dc2b86c875eeeb48127e46ebd3709f8939383b563b27751b645a1a84`
- 0.12 MB — `agentKv:blob:fce06a352f0356012c65d6d3892a048f76a8a50100bd134a13a7c83ab8bc5e57`
- 0.1 MB — `agentKv:blob:fb70bc76044fe1adbdec7fab23a5f051e0afa578c42572601b45ea1d485ecf76`
- 0.09 MB — `agentKv:blob:2440cdf5c20c47b6abed11ac2892819e40f5e425cbb5d695b6d3429bd3fd9bcc`
- 0.08 MB — `agentKv:blob:fa3efe3dc123978212dc2406cceaefd2b961ccefd90c9f49c9831f7acc89c275`
- 0.07 MB — `agentKv:blob:e45e7d45de1448e711fe9b7ac5563e5191cabe4f01c8162f66a6e7152e00a150`

Top 10 records share: 29.02% of table payload.

### Session `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3`

Page size 4096, page count 489, allocated 0.002 GB, freelist 41 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 283 rows, payload 0.002 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 200 | 0.002 GB | 0.11 MB |
| `agentHost` | 83 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.11 MB — `agentKv:blob:d697f270ecff5e40769196408d3c58c81fd313cf2baccf29e09de433ebb2be8c`
- 0.07 MB — `agentKv:blob:17e719ab82d0ca8209f1b0c026e14ce999ffc5d8fc0b8eef9d0beb89196eb07b`
- 0.07 MB — `agentKv:blob:e4578309daeccf1af0dd4038827ad2a23d413232ee0472eaa8bd0c48e430c295`
- 0.06 MB — `agentKv:blob:6de1a1082ffc754712a31a189ba7fc6fe72d681a34a1777fa479e180ea610a7b`
- 0.05 MB — `agentKv:blob:4f014ab5ac906c501c1ab24de8e877b83c8f477225a9f7d75fb6fa4421e2493f`
- 0.05 MB — `agentKv:blob:ef3a378c409b643a1dd7bd28c5e7207f612a2f01ccaff41e02e79aa3d1f80ea2`
- 0.05 MB — `agentKv:blob:ede317b0cb407d02c740793d9075473d78787df0b2b5d00fd421f8411c5bb900`
- 0.04 MB — `agentKv:blob:273a5381290ff0bee47242cd15995cc1e75ace6a867dbaa8c444ce16fe0d0c58`

Top 10 records share: 36.66% of table payload.

### Session `8695e1b4-1857-407b-9642-dd595009b92e`

Page size 4096, page count 433, allocated 0.002 GB, freelist 14 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 399 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 316 | 0.001 GB | 0.04 MB |
| `agentHost` | 83 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.04 MB — `agentKv:blob:dc0983878d262c2d1d1ed10b85c9157351b18ac0df253890e9d4caf96f6b3808`
- 0.04 MB — `agentKv:blob:7a5daca6cccd61f859e6ff44778c67fd9334409cc313e04b1565b3f61cd58ff5`
- 0.03 MB — `agentKv:blob:f1f7a96c49895d25f738b86d8a0578301c102b545df8590a0b79a16dabd5211e`
- 0.03 MB — `agentKv:blob:2dc3775c50072ad4b86beda07349395c0f4d3d9962d92fcd9ae367b8de4452a2`
- 0.02 MB — `agentKv:blob:0f680e6f3948e7c15acf60d41c69387a1c430f300e0a1ee28dcaa2bc91a7f002`
- 0.02 MB — `agentKv:blob:4bb02fc4a0407ec2b04095f011a040146cff8560277e4ae2f33f7af096634c56`
- 0.02 MB — `agentKv:blob:52b0c516e95d148414e1c5f8f5b0804e7c6a8c450f1fdc5efe727401219d87f1`
- 0.02 MB — `agentKv:blob:06f21edecfe669633b189765901dbf7829750ffe900e0927eee460214ffb5762`

Top 10 records share: 17.21% of table payload.

### Session `08ee07ff-df91-4530-af3e-b836a5f8173e`

Page size 4096, page count 401, allocated 0.002 GB, freelist 47 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 227 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 162 | 0.001 GB | 0.06 MB |
| `agentHost` | 65 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.06 MB — `agentKv:blob:4e149ce641a8bc49f2db6c7333ec2aab224affff392e1d58e2761e860690f620`
- 0.05 MB — `agentKv:blob:7c16b8afa9052bcf5847ee5f32064e6abbe46175c910b73e69037fd594e3afbe`
- 0.05 MB — `agentKv:blob:e5d2912331c5e0bdf9d230ea461a0e463ff6676cf28c73b1d60f639676c82f17`
- 0.04 MB — `agentKv:blob:b42b14109856d73e8033a217a6d05e4fec737b187ca87e7b2746caf793e45a64`
- 0.04 MB — `agentKv:blob:715cd1cf103aa99c1e679147a58ee499af5c02f35d066b1d11dbbc5de8d6726b`
- 0.04 MB — `agentKv:blob:d69e05e0d59a72ad44415bf692753b215224702b319b118892aa538f4b0f8210`
- 0.04 MB — `agentKv:blob:45446260e3c78d7121bb7b2fae2410f28917983fd73ba6436185f6fdbb2accf8`
- 0.03 MB — `agentKv:blob:23705abc244de4af3f4192dfb947875deb338d8790892faab95640b779edd708`

Top 10 records share: 33.26% of table payload.

### Session `f9fdb7b1-3859-474e-bf0b-53924e892019`

Page size 4096, page count 392, allocated 0.001 GB, freelist 49 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 264 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 189 | 0.001 GB | 0.07 MB |
| `agentHost` | 75 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.07 MB — `agentKv:blob:24e2ea0c0352eac9809f6beb44112fe38b7721c776087e44dc73c8dda61ea53a`
- 0.05 MB — `agentKv:blob:793c422e3ac650c7e91dab9ad0b491f33ed2510027e397c22239b9d3c08214be`
- 0.05 MB — `agentKv:blob:bf96a491d7a8e8ab4ee7baee43c78b2e64e6c6f1f1bdd8f21b943d9dd2523209`
- 0.05 MB — `agentKv:blob:da1d8d9ba4430576515fd1c26693a39fa0660b61ff1181bde141e221a2819259`
- 0.04 MB — `agentKv:blob:d7ee94c0d39b21c69b51b3d894c162692c4279515233bf59643daf6372a8ae40`
- 0.04 MB — `agentKv:blob:45446260e3c78d7121bb7b2fae2410f28917983fd73ba6436185f6fdbb2accf8`
- 0.03 MB — `agentKv:blob:70c02f28834155f5ce72972602aa447e9986bd7d75041a7b2efe41edb9a7d1b9`
- 0.03 MB — `agentKv:blob:d8c37275f3299403b563d7e302df03014432543a29b533b550327ae349b5f08e`

Top 10 records share: 34.55% of table payload.

### Session `68985089-6ca4-416b-9206-4f71cb46cec6`

Page size 4096, page count 377, allocated 0.001 GB, freelist 52 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 265 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 188 | 0.001 GB | 0.05 MB |
| `agentHost` | 77 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.05 MB — `agentKv:blob:011460f136b945fbf1e11e01705b5d447834c8be65ee58eea5ec443ca69aa5d0`
- 0.04 MB — `agentKv:blob:14da6f5ba72b7cde606b837463944f5a849c1699878a774d4a01137274567e9e`
- 0.04 MB — `agentKv:blob:d9af3d888f1b9a4fa275b4ced672ca2ed71073cd52fa3fd9fa9e0056a0d94549`
- 0.04 MB — `agentKv:blob:45446260e3c78d7121bb7b2fae2410f28917983fd73ba6436185f6fdbb2accf8`
- 0.03 MB — `agentKv:blob:816f13e0d3a0c80849dfef18d72a5dc2b117d2b0b3178cbd19fa92bbea6cfe59`
- 0.03 MB — `agentKv:blob:a305968d1d3fb1f888bd1404a5c2850c059d22a3f0fab17faf56ad063d1dba18`
- 0.03 MB — `agentKv:blob:8481773016e7bbcbba8104afa827c9d1c9caf309e4c7728510b36414245db64c`
- 0.03 MB — `agentKv:blob:bb0da45d6c18051f6952bf490517a332cdbd2a79d1c90d94dd6b5166d4b2cb02`

Top 10 records share: 30.74% of table payload.

### Session `dc74007c-2d45-47d8-b650-7344aa7da646`

Page size 4096, page count 373, allocated 0.001 GB, freelist 8 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 216 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 149 | 0.001 GB | 0.06 MB |
| `agentHost` | 67 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.06 MB — `agentKv:blob:d3cb5e7d2126bda4d9d449170a3ec36580aeb712eb378f2f526c3bef957076b2`
- 0.05 MB — `agentKv:blob:71fc0b15dd61eb77eb9e17cef2778617c7436e619a371aeda62519cfc1fe4f84`
- 0.05 MB — `agentKv:blob:29a572d2136d7a2c6e46b1a73f3144e97dd12e2e5c902f7f2813f06684c400d0`
- 0.04 MB — `agentKv:blob:1b9b4a49ca20853711d673fbdee57df87b87638c7b8a946a64f7eb649c38f3f2`
- 0.04 MB — `agentKv:blob:a1eeb768c9a2c41ddcdf4aebec6e7c42789e8b7c8eddf9eea8d4339590aa2e6c`
- 0.03 MB — `agentKv:blob:f2d541607afbe438d42bf91b2c46f7b92aa6208c40d2720f77e7954fb72678cf`
- 0.03 MB — `agentKv:blob:7e20aeb8c39e7d7cb0db40f2e119c1b91f59e4a0435aa64df0c18201116ffe22`
- 0.03 MB — `agentKv:blob:46b9f15edbeae29a1b1b370d9080c87c668d5d1fb3fb526d29b17829f18ee4b2`

Top 10 records share: 30.41% of table payload.

### Session `3c56544b-a8f1-4a8e-ae3f-85a9106b527b`

Page size 4096, page count 356, allocated 0.001 GB, freelist 54 pages (0.0 GB). WAL 0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:owningClientInstanceId`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:fileCheckpointsFromFirstTurn`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 312 rows, payload 0.001 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 222 | 0.001 GB | 0.05 MB |
| `agentHost` | 90 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.05 MB — `agentKv:blob:2dc880e46649340b0f6fa700f20ade346235eb80d8c85e69f2007eca670f5f52`
- 0.03 MB — `agentKv:blob:7293561a021dae91a5aa47fea37ef02bb331db532bf7a18a6e8c879c6ac45380`
- 0.03 MB — `agentKv:blob:d770ff196492ba93ae5aeff55f2fe79128cf6f9bd6fc6975d5c6303ef7f86fba`
- 0.02 MB — `agentKv:blob:c3b6381ea31a2ed2f0487e966caa01e272ce4db87385ca94c92b47e4cb83001e`
- 0.02 MB — `agentKv:blob:4068aef7e53fd825e00ebc0cbeadd67b9afdd54485472d55c0e5ec40db0eddcf`
- 0.02 MB — `agentKv:blob:2ba43adf5bdb93d7c67fd8e78c34a8d5ef31887f0e8d254bc7e9176a80305ccb`
- 0.02 MB — `agentKv:blob:bbb2225598ede4b4414c88f02e6fd0b56002d5fe8fa5a2bda8b5041ce365c3e5`
- 0.02 MB — `agentKv:blob:61774b25b4eb6123fb17b7ba571a77aa9ce8b821b0e91d859b07ed8cdbd42c5b`

Top 10 records share: 25.12% of table payload.

### Session `d1775ffa-5969-434a-b901-03f8401778be`

Page size 4096, page count 8, allocated 0.0 GB, freelist 0 pages (0.0 GB). WAL 0.0 GB.

Table `ItemTable`: 4 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentHost` | 4 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentHost:sessionManifest`
- 0.0 MB — `agentHost:legacyMigration`
- 0.0 MB — `agentHost:listingProjection`
- 0.0 MB — `agentHost:owningClientInstanceId`

Top 10 records share: 100.0% of table payload.

Table `cursorDiskKV`: 13 rows, payload 0.0 GB.

| Category | Rows | Size | Largest record |
|---|---:|---:|---:|
| `agentKv:blob` | 8 | 0.0 GB | 0.0 MB |
| `agentHost` | 5 | 0.0 GB | 0.0 MB |

Largest records (keys/ids only):

- 0.0 MB — `agentKv:blob:2d99458b372f05fe95269be6ad9662e53080e6f3d2730762864c220f0ba8bc25`
- 0.0 MB — `agentKv:blob:954b4180355853d8261298825f2c3545ebeebbf46d8adc26e4fc512da593e1b2`
- 0.0 MB — `agentKv:blob:8cd9b606415d1088a4086cd1a89f59d01cb346a48a868e77a1bf31d7c27aaa65`
- 0.0 MB — `agentKv:blob:69577be678861812f93310b7ba823d07d9f5c45888ec278c8e2c53bd1b97dedd`
- 0.0 MB — `agentKv:blob:1ac8d7baab41f70fb699ec28e7c49ca546fdc23dd245e41ec5a2538af396cadc`
- 0.0 MB — `agentKv:blob:950f3421458aa5bd369ca786196f552f657dd692218546be4bcaf060f3f50673`
- 0.0 MB — `agentKv:blob:728269bdea33a6f92cae151ef7f228c50632c6902d72bb97ef0ea13724b8dccd`
- 0.0 MB — `agentKv:blob:24c6923c2cdfc9f4acea7682500532a10dd8624a7aa0618e3bd75eb69183e855`

Top 10 records share: 97.21% of table payload.

## Storage classification

1. **Actual user data/history.** Cursor `cursorDiskKV` / composer tables and Grok `session.sqlite` files are treated as application history unless a table is clearly a cache.
2. **Regenerable caches.** Cursor `CachedData` and similar editor caches are separate from `state.vscdb`.
3. **Temporary or abandoned data.** Only identified if a table or sidecar is empty, leftover, or clearly non-history. None were deleted.
4. **SQLite unused space.** Reported from `freelist_count`. VACUUM was not run.
5. **Unconfirmed purpose.** Any table whose role cannot be established from schema alone is left unclassified.

## Maintenance options (not performed)

| Action | Potential reclaim | History risk | Officially supported? | Backup required? | Reversible? |
|---|---|---|---|---|---|
| Leave databases unchanged | 0 | None | Yes | No | n/a |
| Cursor: delete individual chats in the UI | Unknown until chats are chosen | Yes, selected chats | Yes, Delete chat | Recommended | No, unless exported first |
| Cursor: VACUUM `state.vscdb` | About the freelist size only | Low if app is closed, but rewrites the DB | Not a normal user workflow | Yes | Only from backup |
| Grok: use in-app session archive/delete if present | Unknown | Yes | Only if the product UI provides it | Recommended | No, unless exported |
| Manual deletion of `.vscdb` / `session.sqlite` / WAL / SHM | Large | Severe | No | Yes | Only from backup |

Do not manually delete database files or rows.

## Limitations

- Inspection used SQLite `mode=ro` and `PRAGMA query_only=ON`.
- WAL files were left untouched and were included in size accounting.
- Record values were never selected for display.
- Category names are derived from key prefixes or table/column names only.
- Grok retention/export/archive controls were not exercised.

## Recommended next steps

1. Review this report before any archive or deletion.
2. If history reduction is desired, use each application's own chat/session controls.
3. Export anything that must be kept before deleting chats.
4. Do not VACUUM or replace database files unless a later, separately approved maintenance plan says so.


