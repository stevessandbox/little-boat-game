# Cursor and Grok blob storage investigation — Phase 2

Date: 2026-12-31 13:17:09
Mode: read-only. No database, WAL, or SHM file was modified.
Record values, prompts, conversation text, and source code were not printed.
Previous Phase 1 report preserved at `docs/CURSOR_AND_GROK_STORAGE_INVESTIGATION.md`.

## Executive summary

Cursor `state.vscdb` is **26.845 GB**. `agentKv:blob` accounts for **21.081 GB** across **377617** records. `checkpointId` is **2.882 GB** (1853 rows) and `bubbleId` is **1.615 GB** (188935 rows).

Grok session databases: **24** sessions totaling **25.33 GB**. Unique Grok blob payload across sessions is **20.99 GB**.

Ordinary coding-agent sessions become tens of gigabytes because the applications persist a large content-addressed blob store, plus per-turn checkpoints and message bubbles. SQLite freelist space is negligible, so the size is retained history rather than empty database pages.

Cursor blob content-address check: 377617 of 377617 keys matched SHA-256 of the stored bytes.

Raw metrics: `D:\GitHubRepos\little-boat-game\docs\storage-investigation\phase2_20261231_130343.json`
Inspector log: `D:\GitHubRepos\little-boat-game\docs\storage-investigation\phase2_20261231_130343.log`

## Database structure

### Cursor `state.vscdb`

| Metric | Value |
|---|---:|
| File size | 26.845 GB |
| Page size | 4096 |
| Page count | 7037240 |
| Freelist pages | 4380 |
| Freelist size | 0.017 GB |
| Journal mode | wal |

Tables:

| Table | Rows |
|---|---:|
| `ItemTable` | 345 |
| `composerHeaders` | 66 |
| `cursorDiskKV` | 590993 |
| `remoteAgentHeaders` | 0 |

`composerHeaders` rows: **66**, archived **6**, subagents **5**. Created range: 2025-11-14 17:43:12 to 2026-12-31 12:25:05. Last updated range: 2025-11-21 10:34:45 to 2026-12-31 13:04:13.

Conversation titles were not read.

| Category | Rows | Size | Dominant format | Size buckets |
|---|---:|---:|---|---|
| `agentKv:blob` | 377617 | 21.081 GB | binary | `{"1-16KB": 197771, "16-256KB": 69374, "<1KB": 83872, "256KB-1MB": 24712, ">=1MB": 1888}` |
| `checkpointId` | 1853 | 2.882 GB | json-text | `{"<1KB": 43, "1-16KB": 17, "16-256KB": 421, "256KB-1MB": 403, ">=1MB": 969}` |
| `bubbleId` | 188935 | 1.615 GB | json-text | `{"1-16KB": 176664, "16-256KB": 11532, "256KB-1MB": 691, ">=1MB": 48}` |
| `composerConvHeaders` | 732 | 0.098 GB | json-text | `{"1-16KB": 1, "<1KB": 1, "16-256KB": 730}` |
| `codeBlockPartialInlineDiffFates` | 2677 | 0.012 GB | json-text | `{"<1KB": 890, "1-16KB": 1629, "16-256KB": 158}` |
| `ofsContent` | 3367 | 0.007 GB | empty | `{"<1KB": 3210, "1-16KB": 115, "16-256KB": 38, ">=1MB": 3, "256KB-1MB": 1}` |
| `codeBlockDiff` | 283 | 0.006 GB | json-text | `{"<1KB": 27, "1-16KB": 109, "16-256KB": 147}` |
| `composerData` | 92 | 0.005 GB | json-text | `{"1-16KB": 78, "256KB-1MB": 4, "16-256KB": 9, ">=1MB": 1}` |
| `composer.content.28229fb6e671bc9e63d8ea3c18be4b837f430cef89bfb5fc3cc34567959f95d6` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.2c6fc7890647b32c997352adb834e5e9b666ed01edca0507ab2b85536dcbe8fd` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.1dca44bf553b5fb40554cac8fabc7e81c459034020b42e55d9aa7570fd9e0b5f` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.0b6856d5ee1a886482d5adf08e3cc7b0b0d3e93900ebf327fcfed639ce7e0c52` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.104ed0e13632215159281716058030e3bc0f8fb9b7e757efd95b4f1ca16755bb` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.5bc0fa3de9728fe5a8f87afd9ceb2b1476c7b0320ca4c25e6a493f43708b7385` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.d4726029d7f73b12e74f46ad50bc30530b8e9c57cd163e00b4a0dfc6a35c2e1d` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.cf23566e5745b5b5aa8fb7016c3bf6078094215115fdffd7cfbe85f845fbe856` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.6c053c3120c0a61e979f2dab3ebc0f749a76bd8dcb4ab8b0e63039a9c20c4a59` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.9beff0db632d948d35a22270a86efd6a909692cab730f63991764f08da1c7e7d` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.c8bb30a35ed6eb89c6ff639af9081a7a5e1af97a8d49b998e4aa3bf69ef34393` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |
| `composer.content.4f8b4ca0cbd20a6975a6ae506d9101119e44586975491b8bdb3284b975ee777c` | 1 | 0.0 GB | ascii-text | `{"256KB-1MB": 1}` |

### Key structures

| Pattern | Observed structure |
|---|---|
| `agentKv:blob:<64-hex>` | Content-addressed blob. Phase 2 checked whether the hex suffix equals SHA-256 of the stored bytes. |
| `checkpointId:<composerId>:<id>` | Per-conversation checkpoint payload. |
| `bubbleId:<composerId>:<id>` | Per-message bubble payload. |
| `composerConvHeaders:<id>` | Conversation header/index records in `cursorDiskKV`. |
| `composerData:<id>` | Conversation metadata/state. |
| `agentHost:...` | Agent-host session metadata, anchors, and checkpoint indexes. |

Observed key-part counts:

```json
{
  "composerData|parts=2": 92,
  "inlineDiffs-1763122286529|parts=1": 1,
  "bubbleId|parts=3": 5379,
  "checkpointId|parts=3": 1853,
  "messageRequestContext|parts=3": 56,
  "codeBlockDiff|parts=3": 283,
  "codeBlockPartialInlineDiffFates|parts=3": 2677,
  "inlineDiffs-1763705381558|parts=1": 1,
  "composer.composerHeaders.migratedToTable|parts=1": 1,
  "model-nudge.startup-trigger-session|parts=1": 1,
  "model-nudge.startup-session|parts=1": 1,
  "ofsContent|parts=4": 3367,
  "inlineDiffs-1785736533346|parts=1": 1,
  "inlineDiffs-1791574648792|parts=1": 1,
  "composerRootWriterDiagnostic|parts=2": 69,
  "inlineDiffs-0d6ba7606aad7ac5802473c7875aaf7e|parts=1": 1,
  "inlineDiffs-1795939279288|parts=1": 1,
  "composerConvHeaders|parts=3": 732,
  "agentKv:blob|parts=3": 377617,
  "composerTranscriptHeightTailIde|parts=2": 21,
  "bubbleId|parts=4": 183556,
  "composer.content.e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855|parts=1": 1,
  "composer.content.3f0880331fa827ee4450596df5d3320f6179f3ebe29343fd6c44884ec6234851|parts=1": 1,
  "composer.autoAccept.lastSeenHeadSha|parts=1": 1,
  "composer.autoAccept.lastSeenHeadTimestamp|parts=1": 1,
  "composer.content.a9733d7331de238cbc875448fa54b23a34e2f883fa44685c1c63d7b00368f716|parts=1": 1,
  "composer.content.7b87eea84fa50678b01e3e310f3357cf6ef9c3c35fc1fcacae8ff56fd8c6c1e0|parts=1": 1,
  "composer.content.93bdcf4ec2cdbee79ae526805646107d82ffc46d7a8ed32c555c3ef4c0bc888c|parts=1": 1,
  "composer.content.ebadc9e6f6723d46b471115352fcf5b5381f057d642ae6fc37e8b073726e8351|parts=1": 1,
  "composer.content.f0f730f919cfdd2d63aaa3716aade95ecce28051939d2bbd890d79660802fd86|parts=1": 1,
  "composer.content.72ff6797d2b35a806d2722727533f1c71db689add3e1b9edc2955f3ea7f4957e|parts=1": 1,
  "composer.content.d0c706449c0d1f673a48a14d66c528c4a0fb0394ddd65e2973861e99ad4bcecd|parts=1": 1,
  "composer.content.aa987258f4e7a1d46a483fb42af063e494143b0e77841cb205f840f1b6759555|parts=1": 1,
  "composer.content.1f01fdf25218a7222706c9a35e793f20979976c55dd08ef2a569ccde03c44848|parts=1": 1,
  "composer.content.ec0af211356af569d6ce03831a1082cc3d2109960015ddb5d9036ab3215901a1|parts=1": 1,
  "composer.content.77c4a01e772f0a4a6425bbc2035a16f35dcf93a5034ca0f768cd1509d278bf94|parts=1": 1,
  "composer.content.acdfde2f3ddcad8d2194f3435c557d580dda3c52ad9b27ec029c78d7c37ff404|parts=1": 1,
  "composer.content.1463f1b8da3725e89022dfd93887e7546853f33fd5f8ef22e92e31e4ab3731e7|parts=1": 1,
  "composer.content.932e3fe22c37772a3e38c49dac7fe8c3f5c3f46cc365403019def9243f2be66c|parts=1": 1,
  "composer.content.ab401a0a34990d86426b1648e49b6d2de27704a1c92fa06fbf5479103884e18b|parts=1": 1,
  "composer.content.572c2db8f591fbcd576d4fe6feba5dd314d759200b8831dbee23afacd3b9a2aa|parts=1": 1,
  "composer.content.cd6500d0969d47272c546224b0bcf5c1d26543af34d7cbeb8944a0628192a94d|parts=1": 1,
  "composer.content.284a195f61252abf7a1efe54b56d03eab6431d62f925f161959fff29829c7fe8|parts=1": 1,
  "composer.content.cacbbe7d99e731397608f7160734d74d2712c0be8c2431aa8d896e9c069df6fb|parts=1": 1,
  "composer.content.2a3a61c968ca8d1fc4c0f5b1f378282a9ba4a119f88f71e5cc42c6e17d65ec04|parts=1": 1,
  "composer.content.bdd6911328e405513bb7ba80903803735e2ad1d8878927984681d18afa5fea96|parts=1": 1,
  "composer.content.9d855232e83a5239a15f39de795386f79e3bcade6ac9f4b32d6885627b568528|parts=1": 1,
  "composer.content.7b534872e28c10d0316163b857d2f67d6f36d44b989cad24c23bc221ae4b10d9|parts=1": 1,
  "composer.content.5cb60686184a510cd74873da124f5981325ce3121a7280d4001a40b808209d4b|parts=1": 1,
  "composer.content.942de97a0b7c77900a1e4c36f94fe89bb55d7f916bc23a304b4f0072bf4571d8|parts=1": 1,
  "composer.content.f55cbea2f62cd554af2c7711b645738bdbc0de532f6f4d48b7d0f4a8cc5acd69|parts=1": 1,
  "composer.content.2782652e55058fc5a4186ef2fb80e57a1a8e085cd0d3b6e1d15c633ecf77a3df|parts=1": 1,
  "composer.content.e7d24697d1b3de6ef332a00f080fc521a81c6f5c22e4013752dbe3994233187f|parts=1": 1,
  "composer.content.53e6c77ec84c3fb2f8571fd581a4cf18fee919f710d61498ba383d9e68e12826|
```

Cursor `cursorDiskKV` `agentHost` subtypes:

```json
{}
```

Cursor `ItemTable` subtypes / key kinds:

```json
{
  "telemetry.firstSessionDate": 1,
  "telemetry.currentSessionDate": 1,
  "__$__isNewStorageMarker": 1,
  "__$__targetStorageMarker": 1,
  "history.recentlyOpenedPathsList": 1,
  "cursor/memoriesEnabled": 1,
  "cursorai/donotchange/hasReconciledNewPrivacyModeWithServerOnUpgrade": 1,
  "workbench.explorer.views.state.hidden": 1,
  "workbench.view.search.state.hidden": 1,
  "workbench.scm.views.state.hidden": 1,
  "workbench.panel.markers.hidden": 1,
  "workbench.panel.output.hidden": 1,
  "terminal.hidden": 1,
  "memento/notebookEditors": 1,
  "workbench.panel.pinnedPanels": 1,
  "workbench.panel.placeholderPanels": 1,
  "workbench.auxiliarybar.pinnedPanels": 1,
  "workbench.auxiliarybar.placeholderPanels": 1,
  "workbench.services.onFirstStartupService.hasNotResetJetBrainsMonoFont": 1,
  "workbench.services.onFirstStartupService.isVeryFirstTime": 1,
  "workbench.panel.composerChatViewPane.0e46c23c-b95a-434e-9a57-fb399b3cf9b0.hidden": 1,
  "cursorAuth/stripeMembershipType": 1,
  "storage.serviceMachineId": 1,
  "tooltipServicePipelines": 1,
  "src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentStorage.applicationUser": 1,
  "cursor/agentLayout.sidebarLocation": 1,
  "workbench.view.debug.state.hidden": 1,
  "releaseNotes/lastVersion": 1,
  "cursorupdate.lastUpdatedAndShown.version": 1,
  "workbench.contrib.onboarding.browser.changeRemainingCmdBackspaceKeybindings.04012025.shown": 1,
  "memento/customEditors": 1,
  "~remote.forwardedPortsContainer.hidden": 1,
  "productIconThemeData": 1,
  "colorThemeData": 1,
  "iconThemeData": 1,
  "perf/lastRunningCommit": 1,
  "sync.productQuality": 1,
  "initializing-default-extensions": 1,
  "trusted-publishers-init-migration": 1,
  "workbench.panel.repl.hidden": 1,
  "vscode.typescript-language-features": 1,
  "anysphere.cursor-always-local": 1,
  "workbench.sideBar.size": 1,
  "workbench.auxiliaryBar.size": 1,
  "workbench.panel.size": 1,
  "workbench.panel.lastNonMaximizedHeight": 1,
  "workbench.panel.lastNonMaximizedWidth": 1,
  "workbench.panel.alignment": 1,
  "interactive.sessions": 1,
  "cursorai/featureConfigCache": 1,
  "cursor.featureStatus.dataPrivacyOnboarding": 1,
  "workbench.experiments.statsigBootstrap": 1,
  "vscode.git": 1,
  "cursorAuth/refreshToken": 1,
  "cursorAuth/accessToken": 1,
  "cursorAuth/cachedEmail": 1,
  "cursorAuth/cachedSignUpType": 1,
  "adminSettings.cached": 1,
  "cursorai/donotchange/partnerDataShare": 1,
  "cursorai/donotchange/newPrivacyModeHoursRemainingInGracePeriod": 1,
  "cursorai/donotchange/privacyMode": 1,
  "cursorai/donotchange/newPrivacyMode2": 1,
  "cursorai/serverConfig": 1,
  "extensionsIdentifiers/disabled": 1,
  "extensions.trustedPublishers": 1,
  "aicontext.personalContext": 1,
  "workbench.contrib.onboarding.browser.changeManagement.v2.shown": 1,
  "workbench.contrib.onboarding.browser.gettingStarted.contribution.ts.firsttime": 1,
  "workbench.contrib.onboarding.browser.changeManagement.03122025.shown": 1,
  "workbench.contrib.onboarding.browser.changeManagement.03262025.shown": 1,
  "workbench.contrib.onboarding.browser.changePopup.03292025.shown": 1,
  "editorFontInfo": 1,
  "editorGroupWatermark.whenConditions": 1,
  "workbench.backgroundComposer.persistentData": 1,
  "cursor/composerAutocompleteHeuristicsEnabled": 1,
  "cursor/composerAutocompleteHeuristicsAutoApplied": 1,
  "composer.hasReopenedOnce": 1,
  "workbench.editor.languageDetectionOpenedLanguages.global": 1,
  "chat.workspaceTransfer": 1,
  "extensionsAssistant/recommendations": 1,
  "notifications.perSourceDoNotDisturbMode": 1,
  "redhat.fabric8-analytics": 1,
  "cursor/terminalExecutionServiceV3HealthCheckResult": 1,
  "workbench.panel.composerChatViewPane.38c1b08c-74e0-4e8b-92b9-7e912bfe5ae8.hidden": 1,
  "cursorai/featureStatusCache": 1,
  "backgroundComposer.windowBcMapping": 1,
  "cursorAuth/stripeSubscriptionStatus": 1,
  "workbench.panel.composerChatViewPane.0c0cb3de-edd4-4383-87ca-69957f039c8c.hidden": 1,
  "anysphere.cursor-brow
```

### Sample JSON shapes

Shapes list field names and types only. String contents are omitted.

#### `composerData`

```json
{
  "_v": "int",
  "composerId": "str(len=36)",
  "richText": "str(len=0)",
  "hasLoaded": "bool",
  "text": "str(len=0)",
  "fullConversationHeadersOnly": [
    "<empty list>"
  ],
  "conversationMap": {},
  "status": "str(len=4)",
  "context": {
    "composers": [
      "<empty list>"
    ],
    "quotes": [
      "<empty list>"
    ],
    "selectedCommits": [
      "<empty list>"
    ],
    "selectedPullRequests": [
      "<empty list>"
    ],
    "selectedImages": [
      "<empty list>"
    ],
    "folderSelections": [
      "<empty list>"
    ],
    "fileSelections": [
      "<empty list>"
    ],
    "selections": [
      "<empty list>"
    ],
    "terminalSelections": [
      "<empty list>"
    ],
    "selectedDocs": [
      "<empty list>"
    ],
    "externalLinks": [
      "<empty list>"
    ],
    "cursorRules": [
      "<empty list>"
    ],
    "cursorCommands": [
      "<empty list>"
    ],
    "uiElementSelections": [
      "<empty list>"
    ],
    "consoleLogs": [
      "<empty list>"
    ],
    "mentions": {
      "composers": "dict",
      "quotes": "dict",
      "selectedCommits": "dict",
      "selectedPullRequests": "dict",
      "gitDiff": "list",
      "gitDiffFromBranchToMain": "list",
      "selectedImages": "dict",
      "useWeb": "list",
      "folderSelections": "dict",
      "fileSelections": "dict",
      "terminalFiles": "dict",
      "selections": "dict",
      "terminalSelections": "dict",
      "selectedDocs": "dict",
      "externalLinks": "dict",
      "useLinterErrors": "list",
      "useDiffReview": "list",
      "useGenerateRules": "list",
      "useContextPicking": "list",
      "useRememberThis": "list",
      "diffHistory": "list",
      "cursorRules": "dict",
      "cursorCommands": "dict",
      "autoContext": "list",
      "uiElementSelections": "dict",
      "consoleLogs": "dict",
      "ideEditorsState": "list"
    }
  },
  "gitGraphFileSuggestions": [
    "<empty list>"
  ],
  "generatingBubbleIds": [
    "<empty list>"
  ],
  "isReadingLongFile": "bool",
  "codeBlockData": {},
  "originalFileStates": {},
  "newlyCreatedFiles": [
    "<empty list>"
  ],
  "newlyCreatedFolders": [
    "<empty list>"
  ],
  "createdAt": "int",
  "hasChangedContext": "bool",
  "activeTabsShouldBeReactive": "bool",
  "capabilities": [
    "list[16]",
    {
      "type": "int",
      "data": "dict"
    }
  ],
  "isFileListExpanded": "bool",
  "browserChipManuallyDisabled": "bool",
  "browserChipManuallyEnabled": "bool",
  "unifiedMode": "str(len=5)",
  "forceMode": "str(len=4)",
  "usageData": {},
  "allAttachedFileCodeChunksUris": [
    "<empty list>"
  ],
  "modelConfig": {
    "modelName": "str(len=7)",
    "maxMode": "bool"
  },
  "subComposerIds": [
    "<empty list>"
  ],
  "capabilityContexts": [
    "<empty list>"
  ],
  "todos": [
    "<empty list>"
  ],
  "isQueueExpanded": "bool",
  "hasUnreadMessages": "bool",
  "gitHubPromptDismissed": "bool",
  "totalLinesAdded": "int",
  "totalLinesRemoved": "int",
  "addedFiles": "int",
  "removedFiles": "int",
  "isArchived": "bool",
  "isDraft": "bool",
  "\u2026": "13 more keys"
}
```

#### `inlineDiffs-1763122286529`

```json
[
  "<empty list>"
]
```

#### `bubbleId`

```json
{
  "_v": "int",
  "type": "int",
  "approximateLintErrors": [
    "<empty list>"
  ],
  "lints": [
    "<empty list>"
  ],
  "codebaseContextChunks": [
    "<empty list>"
  ],
  "commits": [
    "<empty list>"
  ],
  "pullRequests": [
    "<empty list>"
  ],
  "attachedCodeChunks": [
    "<empty list>"
  ],
  "assistantSuggestedDiffs": [
    "<empty list>"
  ],
  "gitDiffs": [
    "<empty list>"
  ],
  "interpreterResults": [
    "<empty list>"
  ],
  "images": [
    "<empty list>"
  ],
  "attachedFolders": [
    "<empty list>"
  ],
  "attachedFoldersNew": [
    "<empty list>"
  ],
  "bubbleId": "str(len=36)",
  "userResponsesToSuggestedCodeBlocks": [
    "<empty list>"
  ],
  "suggestedCodeBlocks": [
    "<empty list>"
  ],
  "diffsForCompressingFiles": [
    "<empty list>"
  ],
  "relevantFiles": [
    "<empty list>"
  ],
  "toolResults": [
    "<empty list>"
  ],
  "notepads": [
    "<empty list>"
  ],
  "capabilities": [
    "<empty list>"
  ],
  "capabilityStatuses": {
    "mutate-request": [
      "<empty list>"
    ],
    "start-submit-chat": [
      "<empty list>"
    ],
    "before-submit-chat": [
      "<empty list>"
    ],
    "chat-stream-finished": [
      "<empty list>"
    ],
    "before-apply": [
      "<empty list>"
    ],
    "after-apply": [
      "<empty list>"
    ],
    "accept-all-edits": [
      "<empty list>"
    ],
    "composer-done": [
      "<empty list>"
    ],
    "process-stream": [
      "<empty list>"
    ],
    "add-pending-action": [
      "<empty list>"
    ]
  },
  "multiFileLinterErrors": [
    "<empty list>"
  ],
  "diffHistories": [
    "<empty list>"
  ],
  "recentLocationsHistory": [
    "<empty list>"
  ],
  "recentlyViewedFiles": [
    "<empty list>"
  ],
  "isAgentic": "bool",
  "fileDiffTrajectories": [
    "<empty list>"
  ],
  "existedSubsequentTerminalCommand": "bool",
  "existedPreviousTerminalCommand": "bool",
  "docsReferences": [
    "<empty list>"
  ],
  "webReferences": [
    "<empty list>"
  ],
  "aiWebSearchResults": [
    "<empty list>"
  ],
  "requestId": "str(len=36)",
  "attachedFoldersListDirResults": [
    "<empty list>"
  ],
  "humanChanges": [
    "<empty list>"
  ],
  "summarizedComposers": [
    "<empty list>"
  ],
  "cursorRules": [
    "<empty list>"
  ],
  "contextPieces": [
    "<empty list>"
  ],
  "\u2026": "30 more keys"
}
```

#### `checkpointId`

```json
{
  "files": [
    "<empty list>"
  ],
  "nonExistentFiles": [
    "<empty list>"
  ],
  "newlyCreatedFolders": [
    "<empty list>"
  ],
  "activeInlineDiffs": [
    "<empty list>"
  ],
  "inlineDiffNewlyCreatedResources": {
    "files": [
      "<empty list>"
    ],
    "folders": [
      "<empty list>"
    ]
  }
}
```

#### `messageRequestContext`

```json
{
  "multiFileLinterErrors": [
    "<empty list>"
  ],
  "terminalFiles": [
    "<empty list>"
  ],
  "cursorRules": [
    "<empty list>"
  ],
  "attachedFoldersListDirResults": [
    "<empty list>"
  ],
  "summarizedComposers": [
    "<empty list>"
  ],
  "currentFileLocationData": "str(len=216)",
  "deletedFiles": [
    "<empty list>"
  ],
  "diffsSinceLastApply": [
    "<empty list>"
  ],
  "gitStatusRaw": "str(len=100)",
  "todos": [
    "<empty list>"
  ],
  "projectLayouts": [
    "<empty list>"
  ],
  "mcpDescriptors": [
    "<empty list>"
  ],
  "knowledgeItems": [
    "<empty list>"
  ],
  "ideEditorsState": "str(len=574)"
}
```

#### `codeBlockDiff`

```json
{
  "newModelDiffWrtV0": [
    "list[1]",
    {
      "original": "dict",
      "modified": "list"
    }
  ],
  "originalModelDiffWrtV0": [
    "<empty list>"
  ]
}
```

#### `codeBlockPartialInlineDiffFates`

```json
{
  "fates": [
    "list[1]",
    {
      "removedLines": "list",
      "removedRange": "dict",
      "addedLines": "list",
      "addedRange": "dict",
      "fate": "str"
    }
  ]
}
```

#### `inlineDiffs-1763705381558`

```json
[
  "<empty list>"
]
```

#### `inlineDiffs-1785736533346`

```json
[
  "<empty list>"
]
```

#### `inlineDiffs-1791574648792`

```json
[
  "<empty list>"
]
```

#### `composerRootWriterDiagnostic`

```json
{
  "version": "int",
  "predecessorVerified": "bool",
  "rendererRootBlobIdHex": "str(len=64)",
  "throughWriterSequence": "int",
  "writers": [
    "<empty list>"
  ],
  "writersOmitted": "int",
  "writerInstanceId": "str(len=36)",
  "writtenAtMs": "int"
}
```

#### `inlineDiffs-0d6ba7606aad7ac5802473c7875aaf7e`

```json
[
  "<empty list>"
]
```

#### `inlineDiffs-1795939279288`

```json
[
  "<empty list>"
]
```

#### `ofsContent`

```json
{
  "name": "str(len=15)",
  "version": "str(len=5)",
  "private": "bool",
  "scripts": {
    "dev:be": "str(len=163)",
    "dev:fe": "str(len=29)",
    "dev": "str(len=46)",
    "format": "str(len=60)",
    "format:check": "str(len=60)",
    "format:all": "str(len=31)"
  },
  "devDependencies": {
    "autoprefixer": "str(len=8)",
    "concurrently": "str(len=6)",
    "postcss": "str(len=6)",
    "prettier": "str(len=6)",
    "prettier-plugin-tailwindcss": "str(len=6)"
  },
  "dependencies": {
    "openssl": "str(len=6)"
  }
}
```

#### `composerConvHeaders`

```json
[
  "list[111]",
  {
    "bubbleId": "str(len=36)",
    "type": "int",
    "grouping": {
      "isRenderable": "bool",
      "hasText": "bool",
      "isShortPlainText": "bool",
      "toolDisplayComputed": "bool"
    },
    "contentHeightHint": "int",
    "createdAt": "str(len=24)"
  }
]
```

#### `agentKv:blob`

```json
{
  "role": "str(len=6)",
  "content": "str(len=6395)",
  "providerOptions": {
    "cursor": {
      "systemPromptFingerprint": "dict"
    }
  }
}
```

#### `composerTranscriptHeightTailIde`

```json
{
  "v": "int",
  "t": "int",
  "l": "str(len=57)",
  "h": [
    "list[9]",
    [
      "list[4]",
      "str"
    ]
  ],
  "f": [
    "<empty list>"
  ]
}
```

#### `composer.autoAccept.lastSeenHeadSha`

```json
{
  "d:\\GitHubRepos\\auto-battler": "str(len=40)",
  "d:\\GitHubRepos\\news-platform": "str(len=40)",
  "d:\\GitHubRepos\\the-last-inn": "str(len=40)",
  "d:\\GitHubRepos\\little-boat-game": "str(len=40)",
  "d:\\GitHubRepos\\procedural-character-workshop": "str(len=40)"
}
```

#### `composer.autoAccept.lastSeenHeadTimestamp`

```json
{
  "d:\\GitHubRepos\\auto-battler": "int",
  "d:\\GitHubRepos\\news-platform": "int",
  "d:\\GitHubRepos\\the-last-inn": "int",
  "d:\\GitHubRepos\\little-boat-game": "int",
  "d:\\GitHubRepos\\procedural-character-workshop": "int"
}
```

#### `agentHostImportMeta`

```json
{
  "v": "int",
  "importedTurnCount": "int",
  "lastImportedTurnHex": "str(len=64)",
  "fileCheckpointsMigrated": "bool",
  "lastDaemonTurn": {
    "requestId": "str(len=36)",
    "turnCount": "int"
  }
}
```

#### `composer.content.09ca635912d4bc0f42d55f0b58e738789ce8604fae899a9c1fabc1135d8c6295`

```json
{
  "campaign_days": "int",
  "starting": {
    "gold": "int",
    "food": "int",
    "supplies": "int",
    "reputation": "int"
  },
  "caps": {
    "food": "int",
    "supplies": "int",
    "reputation": "int",
    "relationship": "int"
  },
  "daily": {
    "food_upkeep": "int",
    "wages": "int",
    "base_income": "int",
    "shortage_reputation": "int",
    "unpaid_reputation": "int",
    "decay_reputation": "int",
    "mirelle_reputation": "int",
    "security_loss": "int",
    "security_chance_percent": "int",
    "vesper_discount_percent": "int"
  },
  "actions": {
    "food_crate": {
      "label": "str",
      "cost": "dict",
      "gain": "dict"
    },
    "supply_bundle": {
      "label": "str",
      "cost": "dict",
      "gain": "dict"
    },
    "repair": {
      "label": "str",
      "cost": "dict",
      "gain": "dict",
      "once": "str"
    }
  }
}
```

#### `composer.content.7e1c7d9258694134410ba926ffcbfc1d71fe0fa17039a563b3882d042730c1aa`

```json
{
  "characters": [
    "list[3]",
    {
      "id": "str",
      "name": "str",
      "title": "str",
      "accent": "str",
      "summary": "str",
      "gameplay": "str",
      "assignment": "dict",
      "starting": "dict"
    }
  ]
}
```

#### `composer.content.08172922c294a1be36a3f5677e8a2d5f081df9cc39723aef448849271a0096aa`

```json
{
  "dialogues": {
    "seren": [
      "list[4]",
      "dict"
    ],
    "mirelle": [
      "list[5]",
      "dict"
    ],
    "vesper": [
      "list[4]",
      "dict"
    ]
  }
}
```

#### `composer.content.bc9bd3a425efb8b86c7cf38dc6d9110582f6ed04e1123d7acb2e1610ee7056cf`

```json
{
  "events": [
    "list[6]",
    {
      "id": "str",
      "title": "str",
      "phase": "str",
      "once": "bool",
      "conditions": "dict",
      "text": "str",
      "choices": "list"
    }
  ]
}
```

#### `composer.content.f556f242840f9b67f9279a755bdce65bc4193381695bae4d8f4f8ed06550e26b`

```json
{
  "dialogues": {
    "seren": [
      "list[4]",
      "dict"
    ],
    "mirelle": [
      "list[5]",
      "dict"
    ],
    "vesper": [
      "list[4]",
      "dict"
    ]
  }
}
```

#### `composer.content.84e38b05520fd7cb4e5b61acffb5a2a86eb067c393d38975565392ce1bb4e804`

```json
{
  "characters": [
    "list[3]",
    {
      "id": "str",
      "name": "str",
      "title": "str",
      "accent": "str",
      "summary": "str",
      "gameplay": "str",
      "routine": "dict",
      "starting": "dict"
    }
  ]
}
```

#### `composer.content.ea77d8ff47fd159b3a727fb30452be1e5e9243b80faaae335a6a176db3ef1c5b`

```json
{
  "characters": [
    "list[3]",
    {
      "id": "str",
      "name": "str",
      "title": "str",
      "accent": "str",
      "summary": "str",
      "gameplay": "str",
      "routine": "dict",
      "starting": "dict"
    }
  ]
}
```

#### `composer.content.a2057990bd65e0535b17932af5c95aeaf5694ada3341a14a9769a5310c4662b0`

```json
{
  "characters": [
    "list[3]",
    {
      "id": "str",
      "name": "str",
      "title": "str",
      "accent": "str",
      "summary": "str",
      "gameplay": "str",
      "routine": "dict",
      "starting": "dict"
    }
  ]
}
```

#### `inlineDiff`

```json
{
  "diffId": "str(len=36)",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=55)",
    "_sep": "int",
    "external": "str(len=65)",
    "path": "str(len=56)",
    "scheme": "str(len=4)"
  },
  "originalTextLines": [
    "list[178]",
    "str(len=12)"
  ],
  "generationUUID": "str(len=36)",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=86)",
    "toolCallId": "str(len=86)",
    "composerGenerationID": "str(len=36)"
  },
  "hideDecorations": "bool",
  "persistedAt": "int"
}
```

#### `composer.content.7b663f010edc7f4aacf970df0cd924a36b8e6117824fef39ee4ebf1364fa1d0b`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.8b703c087e303054711e2c9f3d8512e7e6c148fac5285c4ef936b3f21f0a94c4`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.b67fbe5d4e293e6330174aff9b2bca65c1a56444f8e636a4f421e86f97bd953f`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.c2e6c575c6042b203684f9482f98946c6d5191a413297299bb87eb45e71b44d5`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.5c4ecda0f6266c3948b95d5344a9c22bba11a8fbaf630a2dfa29f76f1192316c`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.0a0c056bb862c1473a3b3ef40512291af5e381eb7cbc025c06329fbe9b9a56c3`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.e0ce2e12a36a43cdb9b838adc3150e9e2316c4bd2cdfee98bfd27e282fd68ce0`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.ae222a4f70551a8ec0616f28325a6ea9365a9d94877aa5a25b379ebff751a199`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.25ca1981c97b78ae1a635a566a78e3d3c4a6916faef4f7a983b09701667196bd`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.66e078d20ff2cede037b8538cc61d7569fd973e62554e4f37372766fb4665dab`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.b619a6a775202683d75f6bbe035d88ff815fb7dc46cc2ae6e0741191248ec86b`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.cdc304aab77f9885e44c8b972efa54ce7dd9cbd73b7b1a3c0b1049addac93437`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.652b662b499d2474e763ba88094b0ad4f27cb169cd52dde5f19927c92be946ac`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.538917f9a3fa5d39776e517218834c6ec6d7764b7a5f295aa73bc33dab20185d`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.2a56f0c19fd90cce8a236fbbc90034b19fb1f45718585381400c4fef5d2fb782`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.0fb1cfbd99a0036771777f45ee95a0dc996ef1f83bee20d0174b287e9248e7bd`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.7c73b673879773f6239009ffe6c5d205c011eb3ad115d085b0a7ec7036dcae7e`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.dd4bf2b124a342d909adaf8fd5a0f8caccb9e5a1eb3ee1a5d5d5c795e78e563b`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.711e29892e33e9c6f3e6708f652dd6b28e9a14a193a5893f7cbd47ec79f9701a`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.1a0d39a0f925fa5bd96a55c1cece90c54c3cb1afdd6907616f091fe54bbc45b6`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.a1b6d11975bad0d2b2c57896079a6a2b987c5bde5ba05a54564482331f8415a2`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.372a6a918769da4b5d90616273a9fb8a57327140ad330a4f4cca93f00d348dbe`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.01880b19e1cdc3eefb03695daa83f777657a2ffca7e65c0c819299011f2702bc`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "extra_if": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.86d9a8f7043e6c4f7218e3888696c8894a94d3712b17a0f208cd918341cacd7a`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "extra_if": "list",
      "after_if": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.ad959c2be2def70d7d9630722a521fc86416856cd334514cde1be79c8eba4617`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "extra_if": "list",
      "after_if": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.8c55b5dd76a578668f2847f7324c39605f921441442e6abb88e3acf8053611c6`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "extra_if": "list",
      "after_if": "list",
      "closing": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.1cd723dfe32d722e8a1ab6f8b18b3ed2f5e4e6d9917d526ac22e60c7a925177e`

```json
{
  "activities": {
    "chickens": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "hay": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sweep": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "sit_seren": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "merchant": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "cat": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "dish": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    },
    "clean": {
      "label": "str",
      "hours": "int",
      "result": "str"
    },
    "look_stranger": {
      "label": "str",
      "hours": "int",
      "flag": "str",
      "result": "str"
    },
    "horses": {
      "label": "str",
      "hours": "int",
      "requires": "str",
      "flag": "str",
      "result": "str"
    }
  },
  "beats": {
    "prologue_snow": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "prologue_eyes": {
      "title": "str",
      "fallen": "list",
      "lines": "list",
      "choices": "list"
    },
    "prologue_collapse": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_hands": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_tell": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_horses": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "choices": "list"
    },
    "day1_bargain": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day1_stay": {
      "title": "str",
      "lines": "list",
      "extra_if": "list",
      "after_if": "list",
      "closing": "list",
      "choices": "list"
    },
    "day1_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day1_evening": {
      "title": "str",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day2_afternoon": {
      "title": "str",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list",
      "choices": "list"
    },
    "day2_evening": {
      "title": "str",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "choices": "list"
    },
    "day2_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_held": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_morning": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "on_enter": "list",
      "extra_if": "list",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_afternoon": {
      "title": "str",
      "clock": "bool",
      "hours": "int",
      "lines": "list",
      "around": "list",
      "activities": "list"
    },
    "day3_evening": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_night": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    },
    "day3_answer": {
      "title": "str",
      "lines": "list",
      "choices": "list"
    }
  }
}
```

#### `composer.content.9c7c241ce8ae6747ab8ad1c493c73902f145cee9a856c841f90f7f48a16e53bb`

```json
{
  "FileVersion": "int",
  "EngineAssociation": "str(len=3)",
  "Category": "str(len=0)",
  "Description": "str(len=103)",
  "Plugins": [
    "list[4]",
    {
      "Name": "str",
      "Enabled": "bool",
      "TargetAllowList": "list"
    }
  ]
}
```

#### `composer.content.ebe0fe549746c0a8afa148b42f42735a723df984b88c9090d71f099d7c225152`

```json
{
  "label": "str(len=9)",
  "mode": "str(len=31)",
  "gpu_utilization_percent": "int",
  "gpu_memory_used_mib": "int",
  "process_working_set_bytes": "int",
  "avg_fps": "NoneType",
  "notes": "str(len=163)"
}
```

#### `composer.content.cf7050b3a6339efa9b94a810adcf907e4bd03952410a71da1c52b77c828f84a5`

```json
{
  "label": "str(len=19)",
  "mode": "str(len=31)",
  "resolution": "str(len=9)",
  "rhi": "str(len=9)",
  "lumen_gi": "bool",
  "lumen_reflections": "bool",
  "virtual_shadow_maps": "bool",
  "ray_tracing": "bool",
  "auto_exposure": "str(len=6)",
  "avg_fps": "float",
  "min_fps": "float",
  "sample_frames": "int",
  "skipped_startup_frames": "int",
  "avg_frame_ms": "float",
  "avg_gpu_ms": "float",
  "gpu_utilization_percent": "int",
  "gpu_memory_nvidia_smi_mib": "int",
  "gpu_memory_local_used_mb": "float",
  "process_working_set_bytes": "int",
  "csv": "str(len=24)",
  "notes": "str(len=331)"
}
```

#### `composer.content.72194dd31dc175fbb2d7dbcbd3ff4f39a0e29eb9349a5fc7111043efd4270e96`

```json
{
  "label": "str(len=12)",
  "mode": "str(len=31)",
  "resolution": "str(len=9)",
  "rhi": "str(len=9)",
  "lumen_gi": "bool",
  "lumen_reflections": "bool",
  "virtual_shadow_maps": "bool",
  "ray_tracing": "bool",
  "auto_exposure": "str(len=6)",
  "avg_fps": "float",
  "min_fps": "float",
  "sample_frames": "int",
  "skipped_startup_frames": "int",
  "avg_frame_ms": "float",
  "avg_gpu_ms": "float",
  "gpu_utilization_percent": "int",
  "gpu_memory_nvidia_smi_mib": "int",
  "gpu_memory_local_used_mb": "float",
  "process_working_set_bytes": "int",
  "csv": "str(len=28)",
  "previous_correction_pass": "str(len=25)",
  "notes": "str(len=262)"
}
```

#### `composer.content.63b3cdabaf5aca6fab00ed193694eb96f6064df6f9550fbb4acff8c0bcf82133`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=14)",
  "Description": "str(len=59)",
  "Category": "str(len=9)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ]
}
```

#### `composer.content.e177d9495eea34dba39cbe29bc351dad0c5e80511feba2e4e4a8efbf6a5d7f9c`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=5)",
  "FriendlyName": "str(len=15)",
  "Description": "str(len=62)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `composer.content.67e7616b4ae58e16c3b8b2778e12e3bfd288fb3062a695958a3af656167deb08`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=16)",
  "Description": "str(len=87)",
  "Category": "str(len=10)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `composer.content.662ba989fcf463638599166ed4449313a67ce6841fb48711216d476cac1be5b0`

```json
{
  "FileVersion": "int",
  "EngineAssociation": "str(len=3)",
  "Category": "str(len=0)",
  "Description": "str(len=0)",
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool",
      "TargetAllowList": "list"
    }
  ]
}
```

#### `composer.content.fafb3e6f8b7d78bf7d6223474eeef4ec3bcbd0b02a0ebb9a836d15a54d465a81`

```json
{
  "FileVersion": "int",
  "EngineAssociation": "str(len=3)",
  "Category": "str(len=0)",
  "Description": "str(len=0)",
  "Plugins": [
    "list[2]",
    {
      "Name": "str",
      "Enabled": "bool",
      "TargetAllowList": "list"
    }
  ]
}
```

#### `composer.content.c340c33945b2225f92c440f1f92a4dd7826689313ec13dd3add398fbbc1f983c`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=16)",
  "Description": "str(len=61)",
  "Category": "str(len=5)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `composer.content.138895113c9e7caf33d3d947cc73749e036294b7e07b26a14f2828ceee3d60dd`

```json
{
  "FileVersion": "int",
  "EngineAssociation": "str(len=3)",
  "Category": "str(len=0)",
  "Description": "str(len=0)",
  "Plugins": [
    "list[3]",
    {
      "Name": "str",
      "Enabled": "bool",
      "TargetAllowList": "list"
    }
  ]
}
```

#### `composer.content.f39dd4d1b386150e0e8279f37725324f122ecaa83b4bbb3af663693cd983a4c7`

```json
{
  "BuildId": "str(len=8)",
  "Modules": {
    "NativeWaterLab": "str(len=31)"
  }
}
```

#### `composer.content.b0e155674ed472d686da7626c90ba143d124cb0e67e8a27ef2dc0a882004ac85`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=18)",
  "Description": "str(len=43)",
  "Category": "str(len=5)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ]
}
```

#### `composer.content.3271ccbda33fe33e105c8a575ee177772bcb0256a3ee1a83d870aec1ebb643a4`

```json
{
  "FileVersion": "int",
  "EngineAssociation": "str(len=3)",
  "Category": "str(len=0)",
  "Description": "str(len=0)",
  "Plugins": [
    "list[4]",
    {
      "Name": "str",
      "Enabled": "bool",
      "TargetAllowList": "list"
    }
  ]
}
```

#### `composer.content.f86c90c9a451dae2756b0bba0f680b1c198c7a5fa47c3e66e6bd626f94ddf370`

```json
{
  "BuildId": "str(len=8)",
  "Modules": {
    "StylisedWaterLab": "str(len=33)"
  }
}
```

#### `composer.content.4da29ff9eaf055ddb7cd05c43f840aa6bf8998d17e284e42ae92a432a80337d1`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=5)",
  "FriendlyName": "str(len=15)",
  "Description": "str(len=100)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[2]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `composer.content.89b1e55d6c3ff0d806ed98b68b10213e3d237ccc84f6700a9c50b43b06fa7374`

```json
{
  "BuildId": "str(len=8)",
  "Modules": {
    "WaterLabHybrid": "str(len=31)"
  }
}
```

#### `composer.content.23dcbbda565076f020e783237f0d3df9c3f6dcac72e94a94543ef56001de4b0c`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=19)",
  "Description": "str(len=82)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[2]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `composer.content.cfbc6b92df468cbc9288f0ec55161aa258b2cdf2b0f439b8f713ec49fd61e2d1`

```json
{
  "BuildId": "str(len=8)",
  "Modules": {
    "RegionalWaterRamp": "str(len=34)",
    "RegionalWaterRampEditor": "str(len=40)"
  }
}
```

#### `composer.content.9816bddd09cabcfe59dc48b6a761316bfb068ff58923aeb29b17cb239d98eeca`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=17)",
  "Description": "str(len=82)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ]
}
```

#### `composer.content.04f94b98b40153bb1f7777d8d12c2ef04329f35d95f6c86b8ac7a2d985028dc4`

```json
{
  "FileVersion": "int",
  "Version": "int",
  "VersionName": "str(len=3)",
  "FriendlyName": "str(len=12)",
  "Description": "str(len=90)",
  "Category": "str(len=8)",
  "EnabledByDefault": "bool",
  "CanContainContent": "bool",
  "Modules": [
    "list[1]",
    {
      "Name": "str",
      "Type": "str",
      "LoadingPhase": "str"
    }
  ],
  "Plugins": [
    "list[1]",
    {
      "Name": "str",
      "Enabled": "bool"
    }
  ]
}
```

#### `inlineDiffUndoRedo-2214b5c9-97b1-4dc7-9515-8bd1a031dce5-0c7ecde7-7ea2-4300-8173-5b8e15a4aa20`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[8]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[494]",
    "str(len=59)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=78)",
    "_sep": "int",
    "external": "str(len=88)",
    "path": "str(len=79)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "list[360]",
    "str(len=59)"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-322e13c8-d9ef-4268-a2c7-d1cfbe37aedf-601c353b-55b3-40fd-b649-f689ce3adf85`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[47]",
    "str(len=66)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=83)",
    "_sep": "int",
    "external": "str(len=93)",
    "path": "str(len=84)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-69e74c29-a1cc-4633-a062-fabed4212f16-45dd8cd1-4fe4-405f-a798-b0f9eb80f81d`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[40]",
    "str(len=70)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=93)",
    "_sep": "int",
    "external": "str(len=103)",
    "path": "str(len=94)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-685568ba-fdfb-4721-8848-a629c64a6f38-0bc636f1-02a5-40e8-9ab8-3aaa24cec00c`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[77]",
    "str(len=63)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=92)",
    "_sep": "int",
    "external": "str(len=102)",
    "path": "str(len=93)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-e77e6b0c-322f-4165-b10a-ffd176584c6b-d1483957-99e6-46bb-b6ab-a8a55f488c80`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[5]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[2846]",
    "str(len=38)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=57)",
    "_sep": "int",
    "external": "str(len=67)",
    "path": "str(len=58)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "list[2744]",
    "str(len=38)"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-e9689013-dcaa-4064-ac6c-35a6cb410753-8ea83eda-4f1a-4338-be8a-196b12c9a231`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[342]",
    "str(len=76)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=94)",
    "_sep": "int",
    "external": "str(len=104)",
    "path": "str(len=95)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-d4c34a82-d90f-4b78-85b3-e8a5e29be3eb-7d9ba76b-c8ae-4671-9d80-174e650f69ce`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[36]",
    "str(len=6)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=93)",
    "_sep": "int",
    "external": "str(len=103)",
    "path": "str(len=94)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-465a6577-efe7-4f92-95ae-a850e01d7581-78f52cf4-3c74-44ac-886c-45be9197e7d9`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[272]",
    "str(len=85)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=96)",
    "_sep": "int",
    "external": "str(len=106)",
    "path": "str(len=97)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-e06e6fd9-4ecf-4c82-a667-7d7719ee2bc5-9da7a672-65d7-4d9e-88e4-1b5bac4160c7`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[42]",
    "str(len=85)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=86)",
    "_sep": "int",
    "external": "str(len=96)",
    "path": "str(len=87)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-54240545-5918-4788-8209-72d63a661ea6-18111a03-6997-4b92-b3f5-92d879642564`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[143]",
    "str(len=81)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=91)",
    "_sep": "int",
    "external": "str(len=101)",
    "path": "str(len=92)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=86)",
    "toolCallId": "str(len=86)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-196c97d9-c46f-49ba-b15d-f693c60389cd-95e8a720-4695-4f78-8a45-a9268d88b8f4`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[167]",
    "str(len=68)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=91)",
    "_sep": "int",
    "external": "str(len=101)",
    "path": "str(len=92)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-c23dcfd4-46db-4414-9294-979ff802a325-d5d73fd9-aef2-4a54-a64e-4d8c8e9070f2`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[28]",
    "str(len=66)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=96)",
    "_sep": "int",
    "external": "str(len=106)",
    "path": "str(len=97)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=87)",
    "toolCallId": "str(len=87)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-2c85dfd5-5450-43be-9559-3b5431e900c0-a57c08ce-f496-4ab9-bc57-d94b37c645f0`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[456]",
    "str(len=22)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=69)",
    "_sep": "int",
    "external": "str(len=79)",
    "path": "str(len=70)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=86)",
    "toolCallId": "str(len=86)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `inlineDiffUndoRedo-2d6d52f9-ab23-4615-aed5-2e2048b595bb-1967b067-e451-4ebf-91d1-087aff68f476`

```json
{
  "id": "str(len=36)",
  "changes": [
    "list[1]",
    {
      "removedTextLines": "list",
      "removedLinesOriginalRange": "dict",
      "addedRange": "dict",
      "removedLinesMetaData": "list",
      "addedLinesMetaData": "list"
    }
  ],
  "pendingRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "newTextLines": [
    "list[389]",
    "str(len=22)"
  ],
  "canUndoUpdates": "bool",
  "showNativeAcceptReject": "bool",
  "uri": {
    "$mid": "int",
    "fsPath": "str(len=68)",
    "_sep": "int",
    "external": "str(len=78)",
    "path": "str(len=69)",
    "scheme": "str(len=4)"
  },
  "generationUUID": "str(len=36)",
  "currentRange": {
    "startLineNumber": "int",
    "endLineNumberExclusive": "int"
  },
  "originalTextLines": [
    "<empty list>"
  ],
  "prompt": "str(len=0)",
  "source": "str(len=21)",
  "createdAt": "int",
  "hideDeletionViewZones": "bool",
  "hideDecorations": "bool",
  "composerMetadata": {
    "composerId": "str(len=36)",
    "codeblockId": "str(len=86)",
    "toolCallId": "str(len=86)",
    "composerGenerationID": "str(len=36)"
  }
}
```

#### `ItemTable:__$__targetStorageMarker`

```json
{
  "history.recentlyOpenedPathsList": "int",
  "cursor/memoriesEnabled": "int",
  "cursorai/donotchange/hasReconciledNewPrivacyModeWithServerOnUpgrade": "int",
  "workbench.explorer.views.state.hidden": "int",
  "workbench.view.search.state.hidden": "int",
  "workbench.scm.views.state.hidden": "int",
  "workbench.panel.markers.hidden": "int",
  "workbench.panel.output.hidden": "int",
  "terminal.hidden": "int",
  "memento/notebookEditors": "int",
  "workbench.panel.pinnedPanels": "int",
  "workbench.panel.placeholderPanels": "int",
  "workbench.auxiliarybar.pinnedPanels": "int",
  "workbench.auxiliarybar.placeholderPanels": "int",
  "workbench.services.onFirstStartupService.hasNotResetJetBrainsMonoFont": "int",
  "workbench.services.onFirstStartupService.isVeryFirstTime": "int",
  "workbench.panel.composerChatViewPane.0e46c23c-b95a-434e-9a57-fb399b3cf9b0.hidden": "int",
  "cursorAuth/stripeMembershipType": "int",
  "storage.serviceMachineId": "int",
  "tooltipServicePipelines": "int",
  "src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentStorage.applicationUser": "int",
  "releaseNotes/lastVersion": "int",
  "cursorupdate.lastUpdatedAndShown.version": "int",
  "workbench.contrib.onboarding.browser.changeRemainingCmdBackspaceKeybindings.04012025.shown": "int",
  "memento/customEditors": "int",
  "~remote.forwardedPortsContainer.hidden": "int",
  "productIconThemeData": "int",
  "colorThemeData": "int",
  "iconThemeData": "int",
  "perf/lastRunningCommit": "int",
  "trusted-publishers-init-migration": "int",
  "workbench.panel.repl.hidden": "int",
  "workbench.view.debug.state.hidden": "int",
  "vscode.typescript-language-features": "int",
  "anysphere.cursor-always-local": "int",
  "workbench.sideBar.size": "int",
  "workbench.auxiliaryBar.size": "int",
  "workbench.panel.size": "int",
  "workbench.panel.lastNonMaximizedHeight": "int",
  "workbench.panel.lastNonMaximizedWidth": "int",
  "\u2026": "286 more keys"
}
```

#### `ItemTable:history.recentlyOpenedPathsList`

```json
{
  "entries": [
    "list[18]",
    {
      "folderUri": "str"
    }
  ]
}
```

#### `ItemTable:workbench.explorer.views.state.hidden`

```json
[
  "list[8]",
  {
    "id": "str(len=7)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:workbench.view.search.state.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=21)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:workbench.scm.views.state.hidden`

```json
[
  "list[4]",
  {
    "id": "str(len=26)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:workbench.panel.markers.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=28)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:workbench.panel.output.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=22)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:terminal.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=8)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:memento/notebookEditors`

```json
{
  "editors": [
    "list[2]",
    {
      "id": "str",
      "displayName": "str",
      "_selectors": "list",
      "priority": "str",
      "providerDisplayName": "str",
      "_options": "dict"
    }
  ]
}
```

#### `ItemTable:workbench.panel.pinnedPanels`

```json
[
  "list[7]",
  {
    "id": "str(len=23)",
    "pinned": "bool",
    "visible": "bool",
    "order": "int"
  }
]
```

#### `ItemTable:workbench.panel.placeholderPanels`

```json
[
  "list[7]",
  {
    "id": "str(len=23)",
    "themeIcon": {
      "id": "str"
    },
    "name": "str(len=8)",
    "isBuiltin": "bool",
    "views": [
      "list[1]",
      "dict"
    ]
  }
]
```

#### `ItemTable:workbench.auxiliarybar.pinnedPanels`

```json
[
  "list[10]",
  {
    "id": "str(len=59)",
    "pinned": "bool",
    "visible": "bool",
    "order": "int"
  }
]
```

#### `ItemTable:workbench.auxiliarybar.placeholderPanels`

```json
[
  "list[10]",
  {
    "id": "str(len=59)",
    "name": "str(len=8)",
    "isBuiltin": "bool"
  }
]
```

#### `ItemTable:workbench.panel.composerChatViewPane.0e46c23c-b95a-434e-9a57-fb399b3cf9b0.hidden`

```json
[
  "list[2]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:tooltipServicePipelines`

```json
{
  "state": [
    "<empty list>"
  ]
}
```

#### `ItemTable:src.vs.platform.reactivestorage.browser.reactiveStorageServiceImpl.persistentStorage.applicationUser`

```json
{
  "cursorCreds": {
    "cppBackendUrl": "str(len=22)",
    "websiteUrl": "str(len=18)",
    "backendUrl": "str(len=22)",
    "authClientId": "str(len=32)",
    "authDomain": "str(len=29)",
    "repoBackendUrl": "str(len=24)",
    "telemBackendUrl": "str(len=22)",
    "cmdkBackendUrl": "str(len=22)",
    "geoCppBackendUrl": "str(len=30)",
    "cppConfigBackendUrl": "str(len=22)",
    "bcProxyUrl": "str(len=22)",
    "credentialsDisplayName": "str(len=4)",
    "originBackendUrl": "str(len=29)",
    "agentBackendUrlPrivacy": {
      "default": "str"
    },
    "agentBackendUrlNonPrivacy": {
      "default": "str"
    },
    "localLoopInferenceUrl": "str(len=36)"
  },
  "cppEnabled": "bool",
  "composerState": {
    "maxOpenTabsMode": "str(len=6)",
    "alwaysKeepComposerInBound": "bool",
    "location2": "str(len=4)",
    "hasMigratedChatLocation": "bool",
    "hasMigratedComposerGlobalConfigsToModeSpecificConfigs": "bool",
    "hasMigratedToAgentIsCmdI": "bool",
    "hasMigratedToBgIsCmdE2": "bool",
    "hasMigratedToDefaultAutoRun": "bool",
    "defaultCapabilities": [
      "<empty list>"
    ],
    "autoApplyFilesOutsideContext": "bool",
    "defaultMode2": "str(len=5)",
    "useCliAgentBackendDev": "bool",
    "useYoloMode": "bool",
    "yoloPrompt": "str(len=0)",
    "yoloCommandAllowlist": [
      "list[609]",
      "str"
    ],
    "yoloCommandDenylist": [
      "<empty list>"
    ],
    "yoloMcpToolsDisabled": "bool",
    "doNotShowYoloModeWarningAgain": "bool",
    "doNotShowFullYoloModeWarningAgain": "bool",
    "selectedFakeStreamerId": "NoneType",
    "yoloDeleteFileDisabled": "bool",
    "yoloDotFilesDisabled": "bool",
    "yoloOutsideWorkspaceDisabled": "bool",
    "yoloEnableRunEverything": "bool",
    "isWebSearchToolEnabled": "bool",
    "isWebSearchToolEnabled2": "bool",
    "isWebSearchToolEnabled3": "NoneType",
    "autoAcceptWebSearchTool": "bool",
    "backgroundComposerEnv": "str(len=3)",
    "areSearchToolsEnabledForAskMode": "bool",
    "useLegacyTerminalTool": "bool",
    "modes4": [
      "list[7]",
      "dict"
    ],
    "codeBlockDisplayPreference": "str(len=9)",
    "thinkingLevel": "str(len=4)",
    "composerMigrationVersion": "int",
    "playwrightProtection": "bool",
    "maxOpenTabsCustomValue": "int",
    "smartAllowlistDenylist": [
      "<empty list>"
    ],
    "enableSmartAuto": "bool",
    "isWebFetchToolEnabled": "NoneType",
    "\u2026": "6 more keys"
  },
  "systemNotificationsEnabled": "bool",
  "mcpServers": [
    "<empty list>"
  ],
  "mcpDisabledTools": [
    "<empty list>"
  ],
  "availableDefaultModels2": [
    "list[60]",
    {
      "name": "str",
      "defaultOn": "bool",
      "supportsAgent": "bool",
      "degradationStatus": "int",
      "tooltipData": "dict",
      "tooltipDataForMaxMode": "dict",
      "supportsThinking": "bool",
      "supportsImages": "bool",
      "supportsMaxMode": "bool",
      "supportsNonMaxMode": "bool",
      "clientDisplayName": "str",
      "serverModelName": "str",
      "isRecommendedForBackgroundComposer": "bool",
      "supportsPlanMode": "bool",
      "supportsSandboxing": "bool",
      "inputboxShortModelName": "str",
      "parameterDefinitions": "list",
      "variants": "list",
      "legacySlugs": "list",
      "idAliases": "list",
      "tagline": "str",
      "cloudAgentEffortModes": "list",
      "supportsSmartModeClassifier": "bool",
      "modelPickerBadges": "list"
    }
  ],
  "backgroundComposerState": {},
  "dialogDontAskAgainPreferences": {},
  "cursorIgnore": {
    "hierarchicalEnabled": "bool",
    "ignoreSymlinks": "bool"
  },
  "teamAdminSettings": {
    "cursorIgnore": {
      "hierarchicalEnabled": "bool",
      "ignoreSymlinks": "bool"
    },
    "extensionSigningSettings": {
      "verificationEnabled": "bool"
    },
    "extensionInstallCooldownSettings": {
      "cooldownHours": "int"
    },
    "extensionSideloadSettings": {
      "vsixInstallBlocked": "bool",
      "vsixInstallBypassExtensionIds": "list"
    
```

#### `ItemTable:workbench.view.debug.state.hidden`

```json
[
  "list[9]",
  {
    "id": "str(len=23)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:memento/customEditors`

```json
{
  "editors": [
    "list[9]",
    {
      "id": "str",
      "displayName": "str",
      "providerDisplayName": "str",
      "priority": "str",
      "selector": "list"
    }
  ]
}
```

#### `ItemTable:~remote.forwardedPortsContainer.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=22)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:productIconThemeData`

```json
{
  "id": "str(len=0)",
  "label": "str(len=7)",
  "settingsId": "str(len=7)",
  "watch": "bool",
  "iconDefinitions": [
    "<empty list>"
  ],
  "iconFontDefinitions": {}
}
```

#### `ItemTable:colorThemeData`

```json
{
  "id": "str(len=86)",
  "label": "str(len=24)",
  "settingsId": "str(len=20)",
  "themeTokenColors": [
    "list[132]",
    {
      "settings": "dict",
      "scope": "str"
    }
  ],
  "semanticTokenRules": [
    "<empty list>"
  ],
  "extensionData": {
    "_extensionId": "str(len=33)",
    "_extensionIsBuiltin": "bool",
    "_extensionName": "str(len=13)",
    "_extensionPublisher": "str(len=19)"
  },
  "colorMap": {
    "activityBar.background": "str(len=7)",
    "activityBar.border": "str(len=9)",
    "activityBar.foreground": "str(len=7)",
    "activityBarBadge.background": "str(len=7)",
    "activityBarBadge.foreground": "str(len=7)",
    "badge.background": "str(len=7)",
    "badge.foreground": "str(len=7)",
    "breadcrumb.activeSelectionForeground": "str(len=7)",
    "breadcrumb.background": "str(len=7)",
    "breadcrumb.foreground": "str(len=9)",
    "breadcrumbPicker.background": "str(len=7)",
    "button.background": "str(len=7)",
    "button.foreground": "str(len=7)",
    "button.hoverBackground": "str(len=7)",
    "button.secondaryBackground": "str(len=7)",
    "button.secondaryForeground": "str(len=7)",
    "button.secondaryHoverBackground": "str(len=7)",
    "debugExceptionWidget.background": "str(len=7)",
    "debugExceptionWidget.border": "str(len=7)",
    "debugToolBar.background": "str(len=7)",
    "diffEditor.insertedTextBackground": "str(len=9)",
    "diffEditor.removedTextBackground": "str(len=9)",
    "dropdown.background": "str(len=7)",
    "dropdown.border": "str(len=7)",
    "dropdown.foreground": "str(len=7)",
    "editor.background": "str(len=7)",
    "editor.findMatchBackground": "str(len=9)",
    "editor.findMatchHighlightBackground": "str(len=9)",
    "editor.findRangeHighlightBackground": "str(len=9)",
    "editor.foreground": "str(len=7)",
    "editor.hoverHighlightBackground": "str(len=7)",
    "editor.inactiveSelectionBackground": "str(len=9)",
    "editor.lineHighlightBackground": "str(len=9)",
    "editor.lineHighlightBorder": "str(len=7)",
    "editor.rangeHighlightBackground": "str(len=9)",
    "editor.selectionBackground": "str(len=9)",
    "editor.selectionHighlightBackground": "str(len=9)",
    "editor.snippetFinalTabstopHighlightBorder": "str(len=7)",
    "editor.snippetTabstopHighlightBackground": "str(len=9)",
    "editor.wordHighlightBackground": "str(len=9)",
    "\u2026": "205 more keys"
  },
  "watch": "bool"
}
```

#### `ItemTable:iconThemeData`

```json
{
  "id": "str(len=32)",
  "label": "str(len=13)",
  "settingsId": "str(len=7)",
  "styleSheetContent": "str(len=96009)",
  "hasFileIcons": "bool",
  "hasFolderIcons": "bool",
  "hidesExplorerArrows": "bool",
  "extensionData": {
    "_extensionId": "str(len=24)",
    "_extensionIsBuiltin": "bool",
    "_extensionName": "str(len=17)",
    "_extensionPublisher": "str(len=6)"
  }
}
```

#### `ItemTable:workbench.panel.repl.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=25)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:vscode.typescript-language-features`

```json
{
  "VSCode.ABExp.FeatureData": {
    "features": [
      "list[22]",
      "str"
    ],
    "assignmentContext": "str(len=570)",
    "configs": [
      "list[1]",
      "dict"
    ]
  }
}
```

#### `ItemTable:anysphere.cursor-always-local`

```json
{
  "unique_cpp_user_id": "str(len=21)"
}
```

#### `ItemTable:interactive.sessions`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursorai/featureConfigCache`

```json
{
  "dataPrivacyOnboarding": "int",
  "sendToBackgroundFractionEnabled": "int",
  "readFilesToolMaxLines": "int",
  "readFileToolMaxChars": "int",
  "readFilesToolMaxFileSizeInBytes": "int",
  "applyButtonLineLimit": "int",
  "semSearchInCmdP": "int",
  "editFileToolMaxFileSizeInLinesBeforeSwitchingToSearchReplace": "int",
  "editFileToolMaxFileSizeInCharactersBeforeSwitchingToSearchReplace": "int",
  "fileSearchToolMaxResults": "int",
  "cmdkWarmCacheDelayMs": "int",
  "composerWarmCacheDelayMs": "int",
  "composerDiffMaxComputationTimeMs": "int",
  "listDirV2ClientSideCharacterBudget": "int",
  "readFileV2ToolMaxFileSizeInBytes": "int",
  "composerMaxOpenTabs": "int",
  "chatSuggestionsTtlMs": "int"
}
```

#### `ItemTable:workbench.experiments.statsigBootstrap`

```json
{
  "feature_gates": {
    "156609659": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "173332617": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1322878760": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "2558416939": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "4178457516": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "3298689509": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1423550883": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "4004456184": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "2759778971": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1864567638": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "692184470": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "992235361": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "191413671": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1486231522": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1529174192": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1580424940": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1813652357": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "2575529610": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "750097728": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "451434348": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1336890297": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "2690109926": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "1681331738": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "2796402246": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "3437073410": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "id_type": "str",
      "value": "bool"
    },
    "3749415839": {
      "name": "str",
      "rule_id": "str",
      "secondary_exposures": "list",
      "
```

#### `ItemTable:vscode.git`

```json
{
  "userAndEmailCacher.gitAuthorName": "str(len=13)",
  "userAndEmailCacher.gitAuthorEmail": "str(len=29)",
  "autofetch.didInformUser": "bool"
}
```

#### `ItemTable:adminSettings.cached`

```json
{
  "allowedModels": [
    "<empty list>"
  ],
  "blockedModels": [
    "<empty list>"
  ],
  "sandGroupAccessMode": "int",
  "dotCursorProtection": "bool",
  "browserFeatures": "bool",
  "computerUse": "bool",
  "browserOriginAllowlist": [
    "<empty list>"
  ],
  "byokDisabled": "bool",
  "marketplaceLeaderboardDisabled": "bool",
  "enforceHooksReadiness": "bool",
  "networkDenylist": [
    "<empty list>"
  ],
  "networkAllowlist": [
    "<empty list>"
  ],
  "cloudAgentEgressAllowlist": [
    "<empty list>"
  ],
  "memberSlackManagedWorkspaces": [
    "<empty list>"
  ],
  "memberSlackManagedWorkspacesUnreadable": "bool",
  "remotePermissionsFilePaths": [
    "<empty list>"
  ],
  "localPermissionsFilePath": [
    "<empty list>"
  ],
  "permissionsFileOverridesAutoRun": "bool",
  "autoReview": {
    "allowInstructions": [
      "<empty list>"
    ],
    "blockInstructions": [
      "<empty list>"
    ]
  },
  "sharedConversationSettings": {
    "enabled": "bool",
    "allowedVisibilities": [
      "<empty list>"
    ],
    "allowPublicIndexing": "bool"
  },
  "sharedCanvasSettings": {
    "enabled": "bool"
  },
  "cursorBlameSettings": {
    "enabled": "bool"
  },
  "projectsSettings": {
    "enabled": "bool",
    "proofDisabledRepositories": [
      "<empty list>"
    ]
  },
  "attributionControls": {
    "disableAttribution": "bool"
  },
  "pullRequestPreferences": {
    "prReviewOpenDestination": "int"
  },
  "remoteControlV2Policy": {
    "enabled": "bool",
    "automaticRegistrationEnabled": "bool",
    "available": "bool",
    "automaticRegistrationReleased": "bool"
  }
}
```

#### `ItemTable:cursorai/donotchange/newPrivacyMode2`

```json
{
  "privacyMode": "str(len=24)"
}
```

#### `ItemTable:cursorai/serverConfig`

```json
{
  "bugConfigResponse": {
    "bugBotV1": {
      "backgroundCallFrequencyMs": "int"
    }
  },
  "indexingConfig": {
    "maxConcurrentUploads": "int",
    "absoluteMaxNumberFiles": "int",
    "maxFileRetries": "int",
    "syncConcurrency": "int",
    "autoIndexingMaxNumFiles": "int",
    "indexingPeriodSeconds": "int",
    "incremental": "bool",
    "defaultUserPathEncryptionKey": "str(len=43)",
    "multiRootIndexingEnabled": "bool",
    "copyStatusCheckPeriodSeconds": "int",
    "copyTimeoutSeconds": "int",
    "maxBatchBytes": "int",
    "maxBatchNumRequests": "int",
    "maxSyncMerkleBatchSize": "int"
  },
  "clientTracingConfig": {
    "globalSampleRate": "int",
    "tracesSampleRate": "float",
    "loggerSampleRate": "float",
    "minidumpSampleRate": "int",
    "errorRateLimit": "int",
    "performanceUnitRateLimit": "int",
    "profilesSampleRate": "float",
    "jsonStringifySampleRate": "float"
  },
  "chatConfig": {
    "fullContextTokenLimit": "int",
    "maxRuleLength": "int",
    "maxMcpTools": "int",
    "warnMcpTools": "int",
    "summarizationMessage": "str(len=24)",
    "numSummarizationsBeforeWarningShown": "int",
    "cursorRulesReadFileFixEnabled": "bool",
    "dontSendCtrlCBeforeCommand": "bool",
    "clientStatsigPollIntervalMs": "int",
    "listDirV2PredefinedIgnoreGlobs": [
      "list[3]",
      "str"
    ]
  },
  "configVersion": "str(len=36)",
  "profilingConfig": {},
  "metricsConfig": {
    "enabledInPrivacyMode": "bool",
    "enabledInNonPrivacyMode": "bool"
  },
  "backgroundComposerConfig": {
    "enableBackgroundAgent": "bool",
    "showBackgroundAgentInBetaSettings": "bool",
    "windowInWindowPreloadCount": "int",
    "windowInWindowPingIntervalMs": "int",
    "showBackgroundAgentDisclaimer": "bool",
    "showBackgroundAgentSlackAd": "bool",
    "showBackgroundAgentHistoryAction": "bool",
    "maxWindowInWindows": "int",
    "maxMultiRepoEnvironmentRepos": "int",
    "allowMixedHostEnvironmentRepos": "bool",
    "allowMixedHostBitbucketCloudRepos": "bool",
    "allowMixedHostBitbucketDataCenterRepos": "bool",
    "allowMixedHostAzureDevopsRepos": "bool",
    "cloudAgentComputerUse": "bool"
  },
  "modelMigrations": [
    "list[168]",
    {
      "id": "str",
      "modelSetting": "str",
      "targetModel": "str",
      "previousModel": "str",
      "migrateModeModels": "bool"
    }
  ],
  "memoryMonitorConfig": {
    "baseThresholdMb": "int",
    "criticalOffsetMb": "int",
    "processMemoryIntervalSec": "int"
  },
  "folderSizeLimit": {
    "maxTotalBytes": "int",
    "maxNumFiles": "int"
  },
  "gitIndexingConfig": {
    "enabled": "bool"
  },
  "traceConfig": {
    "bufferSize": "int",
    "flushIntervalMs": "int",
    "sampleRate": "float",
    "internalSampleRate": "float",
    "internalExtHostSampleRate": "float"
  },
  "runTerminalServerConfig": {
    "compositeShellCommands": [
      "list[52]",
      "str"
    ]
  },
  "onlineMetricsConfig": {
    "enabled": "bool",
    "maxRequestsTracked": "int",
    "maxRequestsTrackedMb": "int",
    "maxRequestRetentionSeconds": "int",
    "numCommitsTracked": "int",
    "timeIntervalsTrackedMinutes": [
      "list[3]",
      "int"
    ],
    "tooBigFileSizeBytes": "int"
  },
  "interactionConfig": {
    "metricsEnabled": "bool",
    "profilingIntervalSec": "int",
    "metricsIntervalSec": "int",
    "profilingMaxBufferSize": "int",
    "profilingInteractionDurationThresholdMs": "int",
    "profilingSampleIntervalMs": "int",
    "metricsMinInteractionsForLoaf": "int",
    "metricsMinForegroundTimeMs": "int",
    "metricsCombinedInpDropHighestCount": "int",
    "metricsClickInpDropHighestCount": "int",
    "metricsKeypressInpDropHighestCount": "int",
    "metricsStartupThresholdSec": "int",
    "analyticsSummaryEveryNWindows": "int",
    "extHostLagSummaryIntervalSec": "int"
  },
  "agentTelemetryConfig": {
    "enabled": "bool"
  },
  "clientVersionStatus": {
    "updateLevel": "str(len=24)",
    "currentClientVersion": "str(len=6)",
    "min
```

#### `ItemTable:extensionsIdentifiers/disabled`

```json
[
  "<empty list>"
]
```

#### `ItemTable:extensions.trustedPublishers`

```json
{
  "dbaeumer": {
    "publisher": "str(len=8)",
    "publisherDisplayName": "str(len=8)"
  },
  "bradlc": {
    "publisher": "str(len=6)",
    "publisherDisplayName": "str(len=6)"
  },
  "esbenp": {
    "publisher": "str(len=6)",
    "publisherDisplayName": "str(len=6)"
  },
  "vscjava": {
    "publisher": "str(len=7)",
    "publisherDisplayName": "str(len=7)"
  },
  "redhat": {
    "publisher": "str(len=6)",
    "publisherDisplayName": "str(len=7)"
  }
}
```

#### `ItemTable:editorFontInfo`

```json
[
  "list[2]",
  {
    "pixelRatio": "float",
    "fontFamily": "str(len=34)",
    "fontWeight": "str(len=6)",
    "fontSize": "int",
    "fontFeatureSettings": "str(len=22)",
    "fontVariationSettings": "str(len=6)",
    "lineHeight": "int",
    "letterSpacing": "int",
    "version": "int",
    "isTrusted": "bool",
    "isMonospace": "bool",
    "typicalHalfwidthCharacterWidth": "float",
    "typicalFullwidthCharacterWidth": "float",
    "canUseHalfwidthRightwardsArrow": "bool",
    "spaceWidth": "float",
    "middotWidth": "float",
    "wsmiddotWidth": "float",
    "maxDigitWidth": "float"
  }
]
```

#### `ItemTable:editorGroupWatermark.whenConditions`

```json
{
  "workbench.action.maximizeChatSize": "bool"
}
```

#### `ItemTable:workbench.backgroundComposer.persistentData`

```json
{
  "dataVersion": "int",
  "showControlPanel": "bool"
}
```

#### `ItemTable:workbench.editor.languageDetectionOpenedLanguages.global`

```json
[
  "list[12]",
  [
    "list[2]",
    "str(len=10)"
  ]
]
```

#### `ItemTable:chat.workspaceTransfer`

```json
[
  "<empty list>"
]
```

#### `ItemTable:extensionsAssistant/recommendations`

```json
{
  "ms-azuretools.vscode-docker": "int",
  "ms-python.python": "int",
  "davidanson.vscode-markdownlint": "int",
  "donjayamanne.githistory": "int",
  "eamodio.gitlens": "int",
  "ms-vscode.powershell": "int",
  "firefox-devtools.vscode-firefox-debug": "int",
  "ms-edgedevtools.vscode-edge-devtools": "int",
  "ms-vscode.cpptools-extension-pack": "int"
}
```

#### `ItemTable:notifications.perSourceDoNotDisturbMode`

```json
[
  "list[7]",
  {
    "id": "str(len=35)",
    "label": "str(len=43)",
    "filter": "int"
  }
]
```

#### `ItemTable:redhat.fabric8-analytics`

```json
{
  "fabric8Version": "str(len=5)"
}
```

#### `ItemTable:workbench.panel.composerChatViewPane.38c1b08c-74e0-4e8b-92b9-7e912bfe5ae8.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:cursorai/featureStatusCache`

```json
{
  "shouldComposerTakeOverCmdKGenerate": "bool",
  "enableAgentWebSearch": "bool",
  "shouldUseReranking": "bool",
  "autoSaveAgenticEdits": "bool",
  "chatUsesTools": "bool",
  "shouldSendCmdKDiffHistory": "bool",
  "shouldUseLongHistoryStack": "bool",
  "modelFallbacksToggleInSettings": "bool",
  "composerSearchThroughUnloadedMessages": "bool",
  "composerFindActionsEnabled": "bool",
  "clientSideParallelToolCalls": "bool",
  "githubConnectionPromptEnabled": "bool",
  "enableGitStatusInSystemPrompt": "bool",
  "enableProjectLayoutsInSystemPrompt": "bool",
  "putIdeEditorsStateInAdditionalDataV2": "bool",
  "enableReviewModeWithModesOnClient": "bool",
  "enableSimpleGlobPatternGeneration": "bool",
  "enableReviewModeForTerminal": "bool",
  "nudgesDisabled": "bool",
  "advancedCodeTrackingAnalytics": "bool",
  "populateListDirV2ResultWithFileExtensions": "bool",
  "enableLayoutSettingsMenu": "bool",
  "enableSendToBackgroundCheckbox": "bool",
  "enableCompactDisplayMode": "bool",
  "forceAiBasedFinishCheckForDevs": "bool",
  "stars_popup_ignore_dont_ask_again": "bool",
  "composer_pmp": "bool",
  "debug_mode_enabled": "bool",
  "auto_open_review_during_plan_build": "bool"
}
```

#### `ItemTable:backgroundComposer.windowBcMapping`

```json
{
  "6": [
    "<empty list>"
  ]
}
```

#### `ItemTable:workbench.panel.composerChatViewPane.0c0cb3de-edd4-4383-87ca-69957f039c8c.hidden`

```json
[
  "list[3]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:anysphere.cursor-browser-extension`

```json
{
  "playwrightConfig": {
    "connectionType": "str(len=7)"
  }
}
```

#### `ItemTable:workbench.view.extensions.state.hidden`

```json
[
  "list[23]",
  {
    "id": "str(len=36)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:fileBasedRecommendations/promptedRecommendations`

```json
{
  "powershell": [
    "list[1]",
    "str(len=20)"
  ]
}
```

#### `ItemTable:workbench.panel.composerChatViewPane.78ad0a8e-8c03-4707-a0f9-bdce0ea989ee.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:vscode.github`

```json
{
  "branchProtection:file:///d%3A/GitHubRepos/personal-ai-local": [
    "<empty list>"
  ],
  "branchProtection:file:///d%3A/GitHubRepos/the-last-inn": [
    "<empty list>"
  ],
  "branchProtection:file:///d%3A/GitHubRepos/procedural-character-workshop": [
    "<empty list>"
  ],
  "branchProtection:file:///d%3A/GitHubRepos/little-boat-game/MyProject": [
    "<empty list>"
  ],
  "branchProtection:file:///d%3A/GitHubRepos/little-boat-game": [
    "<empty list>"
  ]
}
```

#### `ItemTable:terminal.history.entries.dirs`

```json
{
  "entries": [
    "list[40]",
    {
      "key": "str",
      "value": "dict"
    }
  ]
}
```

#### `ItemTable:terminal.history.entries.commands`

```json
{
  "entries": [
    "list[100]",
    {
      "key": "str",
      "value": "dict"
    }
  ]
}
```

#### `ItemTable:cursor.updateDiagnostics.config`

```json
{
  "enabled": "bool",
  "restartTimeThresholdSeconds": "int",
  "attachShipItLog": "bool",
  "maxAttachmentBytes": "int"
}
```

#### `ItemTable:glass.localAgentProjects.v1`

```json
[
  "list[1]",
  {
    "id": "str(len=36)",
    "name": "str(len=39)",
    "workspace": {
      "id": "str",
      "uri": "dict"
    },
    "createdAt": "int",
    "lastUpdatedAt": "int",
    "isArchived": "bool"
  }
]
```

#### `ItemTable:glass.localAgentProjectMembership.v1`

```json
{
  "6bda4cf9-69f2-492b-9cc9-d2500611b5ff": "str(len=36)"
}
```

#### `ItemTable:conversationClassificationScoredConversations`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/1`

```json
{
  "currentVersion": "str(len=6)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=6)"
}
```

#### `ItemTable:cursor/glass.emptyStateSeenTipIds.v1`

```json
[
  "list[19]",
  "str(len=18)"
]
```

#### `ItemTable:cursor/glassSidebarSettings`

```json
{
  "groupBy": "str(len=10)",
  "sortAgentsBy": "str(len=7)",
  "sortGroupsBy": "str(len=6)",
  "compact": "bool",
  "filter": {
    "show": [
      "list[23]",
      "str"
    ]
  },
  "subtitle": {
    "workspace": "bool",
    "environment": "str(len=4)",
    "branch": "bool",
    "environmentIcon": "bool",
    "timestamp": "bool",
    "source": "bool",
    "prState": "bool"
  },
  "sectionOrderByGroupBy": {
    "repository": [
      "list[5]",
      "str"
    ]
  },
  "collapsedSectionIdsByGroupBy": {},
  "removedSectionIds": [
    "<empty list>"
  ]
}
```

#### `ItemTable:cursor/glass.tabs.v2/empty-window/state.json`

```json
{
  "version": "int",
  "stableTabs": [
    "<empty list>"
  ],
  "workspaceTabs": [
    "<empty list>"
  ],
  "activeTarget": {
    "scope": "str(len=9)",
    "tabId": "NoneType"
  },
  "browserSessions": [
    "<empty list>"
  ]
}
```

#### `ItemTable:cursor/localFirstWindowReactivationConfig`

```json
{
  "localRoutingEnabled": "bool",
  "userRoutingEnabled": "bool",
  "inactiveDays": "int",
  "minSupportedClientVersion": "str(len=5)"
}
```

#### `ItemTable:cursor.shutdownHangWatchdog.config`

```json
{
  "perJoinerWarnMs": "int",
  "fireOnWillShutdownTotalMs": "int",
  "processExitTotalMs": "int"
}
```

#### `ItemTable:cursor.rendererPing.config`

```json
{
  "enabled": "bool",
  "pingIntervalMs": "int",
  "blockThresholdMs": "int",
  "collectStackTraces": "bool"
}
```

#### `ItemTable:cloudAgentRepository.agents.google-oauth2%7Cuser_01KA14E9T3D5RAG081BVFNMDMG`

```json
[
  "<empty list>"
]
```

#### `ItemTable:glass.cloudAgentProjects.v1`

```json
[
  "<empty list>"
]
```

#### `ItemTable:glass.cloudAgentProjectMembership.v1`

```json
{}
```

#### `ItemTable:cursor.commands.globalCommands.glass`

```json
{
  "accountId": "str(len=45)",
  "commands": [
    "list[10]",
    {
      "name": "str",
      "content": "str",
      "description": "str",
      "availability": "str",
      "requiresAllWorkspaceFoldersAreGitRepos": "bool"
    }
  ]
}
```

#### `ItemTable:cursor.plugins.installedIds.no-team|no-workspace`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursorAuth/cachedScopedProfile`

```json
{
  "authId": "str(len=45)",
  "displayName": "str(len=15)",
  "pictureUrl": "str(len=104)"
}
```

#### `ItemTable:workbench.view.remote.state.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=8)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:glass/cursor.editorPanelVisibility.agent/6bda4cf9-69f2-492b-9cc9-d2500611b5ff`

```json
{
  "visible": "bool",
  "updatedAtMs": "int"
}
```

#### `ItemTable:workspaceMetadata.entries`

```json
{
  "entries": [
    "list[13]",
    {
      "workspaceId": "str",
      "displayPath": "str",
      "worktreeInfo": "dict",
      "folderUri": "str",
      "paths": "list",
      "trackedGitRepos": "list",
      "workerId": "str",
      "workerName": "str"
    }
  ]
}
```

#### `ItemTable:cursor/glass.tabs.v2/8e12b9bec3258ae5c023978979cf63c2/state.json`

```json
{
  "version": "int",
  "stableTabs": [
    "<empty list>"
  ],
  "workspaceTabs": [
    "<empty list>"
  ],
  "activeTarget": {
    "scope": "str(len=9)",
    "tabId": "NoneType"
  },
  "browserSessions": [
    "<empty list>"
  ]
}
```

#### `ItemTable:cursor/glass.projectSelector.privateWorkerList`

```json
[
  "<empty list>"
]
```

#### `ItemTable:secret`

```json
{
  "type": "str(len=6)",
  "data": [
    "list[95]",
    "int"
  ]
}
```

#### `ItemTable:cursor.plugins.installedIds.no-team|file`

```json
[
  "<empty list>"
]
```

#### `ItemTable:workbench.panel.composerChatViewPane.57085fd9-f04c-42b3-88ea-5ef30e61c97e.hidden`

```json
[
  "list[2]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:cloudEnvironmentTemplate.githubRepos`

```json
[
  "<empty list>"
]
```

#### `ItemTable:agentLayout.shared.v6`

```json
{
  "auxiliaryBarVisible": "bool",
  "auxiliaryBarWidth": "int",
  "editorVisible": "bool",
  "editorWidth": "int",
  "panelVisible": "bool",
  "sidebarVisible": "bool",
  "statusBarVisible": "bool"
}
```

#### `ItemTable:workbench.panel.composerChatViewPane.0d466af5-ef3e-4a98-b5fd-1da4e9023e49.hidden`

```json
[
  "list[2]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:repositoryTracker.paths`

```json
{
  "github.com/stevessandbox/news-platform": {
    "localPath": "str(len=38)",
    "lastAccessed": "int"
  },
  "github.com/stevessandbox/auto-battler": {
    "localPath": "str(len=37)",
    "lastAccessed": "int"
  }
}
```

#### `ItemTable:comms.extensionChecks.v1`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursor.extensions.signatureVerificationBypassList`

```json
[
  "list[11]",
  "str(len=16)"
]
```

#### `ItemTable:cursor.dismissedCreditGrantIds`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursor.mainWatcherStallProbe.config`

```json
{
  "enabled": "bool",
  "flushThresholdMs": "int",
  "anchorIntervalMs": "int",
  "anchorLagMs": "int",
  "cooldownMs": "int",
  "sessionCap": "int"
}
```

#### `ItemTable:mcpService.userToolChoiceSync`

```json
{
  "account": "str(len=45)",
  "pending": [
    "<empty list>"
  ],
  "offered": [
    "<empty list>"
  ]
}
```

#### `ItemTable:adminSettings.lastFetchedManagedSlackWorkspaces`

```json
[
  "list[1]",
  {
    "authId": "str(len=45)",
    "teamId": "NoneType",
    "lists": [
      "<empty list>"
    ]
  }
]
```

#### `ItemTable:cursor.commands.globalCommands.classic`

```json
{
  "accountId": "str(len=45)",
  "commands": [
    "list[14]",
    {
      "name": "str",
      "content": "str",
      "description": "str",
      "availability": "str",
      "requiresAllWorkspaceFoldersAreGitRepos": "bool"
    }
  ]
}
```

#### `ItemTable:cursor.agentsWindow.gateMirror`

```json
{
  "authId": "str(len=45)",
  "gate": "bool",
  "openBeta": "bool",
  "canOptIn": "bool"
}
```

#### `ItemTable:cursor.agentsWindow.requestAccount`

```json
{
  "authId": "str(len=45)",
  "privacyMode": "bool",
  "privacyModeEnum": "int",
  "isAnysphereUser": "bool",
  "teamId": "NoneType",
  "configVersion": "str(len=36)",
  "ignoreDevStatus": "bool"
}
```

#### `ItemTable:anysphere.cursor-agent-exec`

```json
{
  "agentStoreSync.pathHashSalt": "str(len=36)",
  "agentStore.skillRoots.v1": {
    "authId": "str(len=45)",
    "teamId": "NoneType",
    "enabled": "bool",
    "mountKeys": [
      "list[1]",
      "list"
    ],
    "writtenAt": "int"
  }
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/2`

```json
{
  "currentVersion": "str(len=6)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=6)"
}
```

#### `ItemTable:anysphere.cursor-agent-host`

```json
{
  "unique_cpp_user_id": "str(len=21)",
  "agentStoreSync.pathHashSalt": "str(len=36)",
  "agentStore.skillRoots.v1": {
    "authId": "str(len=45)",
    "teamId": "NoneType",
    "enabled": "bool",
    "mountKeys": [
      "list[1]",
      "list"
    ],
    "writtenAt": "int"
  },
  "agentHost.clientInstanceId.ide.321df67522c7add3c96da486118afcfe": "str(len=36)",
  "cursorAgentHost.networkFixAtLaunch.agent_host_remote_no_in_process_fallback": "bool",
  "cursorAgentHost.networkFixAtLaunch.agent_host_local_no_in_process_fallback": "bool",
  "cursorAgentHost.networkFixAtLaunch.agent_host_remote_proxy_handoff": "bool",
  "agentHost.clientInstanceId.ide.82d27f169d048855d2bc1a3d4253e0f7": "str(len=36)",
  "cursorAgentHost.networkFixAtLaunch.drop_expired_system_certificates": "bool",
  "agentHost.clientInstanceId.ide.4fe63062ce063b76764b852e3e8afddf": "str(len=36)",
  "agentHost.clientInstanceId.w4.ide.1797912395561": "str(len=36)",
  "agentHost.clientInstanceId.ide.41c5cb87ce3b24a3774ce02e6d01ad63": "str(len=36)",
  "agentHost.clientInstanceId.w5.ide.1797928653230": "str(len=36)",
  "agentHost.clientInstanceId.ide.f04bf67ad3f38a38f7ff1695a527b600": "str(len=36)",
  "agentHost.clientInstanceId.ide.ecd10e21f88ef73cded7fa246accc5b9": "str(len=36)",
  "agentHost.clientInstanceId.ide.df52031ffa2e93c6d192a36363e1618e": "str(len=36)",
  "agentHost.clientInstanceId.w2.ide.1798017729744": "str(len=36)",
  "agentHost.clientInstanceId.ide.8d7cb09741fa7ee7d44798e977628f8a": "str(len=36)",
  "agentHost.clientInstanceId.w6.ide.1798018639020": "str(len=36)",
  "agentHost.clientInstanceId.w3.ide.1798091732655": "str(len=36)",
  "agentHost.clientInstanceId.w4.ide.1798091746574": "str(len=36)",
  "agentHost.clientInstanceId.w5.ide.1798091770077": "str(len=36)",
  "agentHost.clientInstanceId.w7.ide.1798092339911": "str(len=36)",
  "agentHost.clientInstanceId.w8.ide.1798092483805": "str(len=36)",
  "agentHost.clientInstanceId.w11.ide.1798092916351": "str(len=36)",
  "agentHost.clientInstanceId.ide.67b0aa55e77206b57b99bbd63a97b0b8": "str(len=36)",
  "agentHost.clientInstanceId.ide.492fd408a0bbf6986f85009e69220c61": "str(len=36)",
  "agentHost.clientInstanceId.w15.ide.1798093160320": "str(len=36)",
  "agentHost.clientInstanceId.ide.7d2b07e69e985ab1d8112ae464fa5818": "str(len=36)",
  "agentHost.clientInstanceId.w18.ide.1798093802408": "str(len=36)"
}
```

#### `ItemTable:workbench.panel.composerChatViewPane.2f75db86-f3c8-4b7d-a690-a978ce21d555.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:workbench.panel.composerChatViewPane.c828553e-42a9-453e-97ba-3b8b9a71189c.hidden`

```json
[
  "list[1]",
  {
    "id": "str(len=64)",
    "isHidden": "bool"
  }
]
```

#### `ItemTable:cursor/glass.designAnnotationBrowserPages.v1`

```json
{
  "pages": [
    "<empty list>"
  ]
}
```

#### `ItemTable:glass.display.settings`

```json
{
  "zoomPercent": "int",
  "codeFontSizeCssPx": "int"
}
```

#### `ItemTable:cursor/glass.lastActiveProjectSession`

```json
{
  "kind": "str(len=7)",
  "authId": "str(len=45)",
  "startedAtMs": "int",
  "settingKnownAtMs": "int",
  "rosterListedAtMs": "int",
  "ended": {
    "atMs": "int",
    "kind": "str(len=13)"
  }
}
```

#### `ItemTable:cursor/glass.deployIntentPill.state.v1.google-oauth2%7Cuser_01KA14E9T3D5RAG081BVFNMDMG`

```json
{
  "impressionCount": "int",
  "showings": [
    "<empty list>"
  ],
  "consecutiveDismissals": "int",
  "newAgentDraftKeys": {
    "empty-state-draft": {
      "key": "str",
      "touchedAtMs": "int"
    }
  }
}
```

#### `ItemTable:cloudAgentRepository.serverPinnedBcIds.google-oauth2%7Cuser_01KA14E9T3D5RAG081BVFNMDMG`

```json
[
  "<empty list>"
]
```

#### `ItemTable:cursor/glass.lastActiveProjectSnapshot`

```json
{
  "authId": "str(len=45)",
  "projectsEnabled": "bool",
  "noProjectReason": "str(len=4)"
}
```

#### `ItemTable:cloudEnvironmentTemplate.scmTruncatedInstallations`

```json
{}
```

#### `ItemTable:cloudEnvironmentTemplate.scmBitbucketServerHosts`

```json
{}
```

#### `ItemTable:cursor/glass.additionalProjects`

```json
[
  "list[1]",
  {
    "type": "str(len=9)",
    "id": "str(len=42)",
    "name": "str(len=12)",
    "lastUsedAt": "int",
    "displayPath": "str(len=27)",
    "workspaceIdentifier": {
      "id": "str",
      "uri": "dict"
    }
  }
]
```

#### `ItemTable:cursor/glass.removedProjects`

```json
[
  "<empty list>"
]
```

#### `ItemTable:glass/cursor.editorPanelVisibility.agent/empty-state-draft`

```json
{
  "visible": "bool",
  "updatedAtMs": "int"
}
```

#### `ItemTable:cursor/glass.tabs.v2/321df67522c7add3c96da486118afcfe/state.json`

```json
{
  "version": "int",
  "stableTabs": [
    "<empty list>"
  ],
  "workspaceTabs": [
    "<empty list>"
  ],
  "activeTarget": {
    "scope": "str(len=9)",
    "tabId": "NoneType"
  },
  "browserSessions": [
    "<empty list>"
  ]
}
```

#### `ItemTable:cursor/glass.sidebarSectionExpandedVisibleCounts.v1`

```json
{}
```

#### `ItemTable:cursor/glass.sidebarSectionExpandedAt.v1`

```json
{
  "repo:github.com/stevessandbox/news-platform": "int",
  "repo:github.com/stevessandbox/auto-battler": "int"
}
```

#### `ItemTable:glass/cursor.editorPanelVisibility.agent/6b63f415-4461-4d08-bb4f-dfcc0b8c88ef`

```json
{
  "visible": "bool",
  "updatedAtMs": "int"
}
```

#### `ItemTable:cursor/glass.tabs.v2/4fe63062ce063b76764b852e3e8afddf/state.json`

```json
{
  "version": "int",
  "stableTabs": [
    "<empty list>"
  ],
  "workspaceTabs": [
    "<empty list>"
  ],
  "activeTarget": {
    "scope": "str(len=9)",
    "tabId": "NoneType"
  },
  "browserSessions": [
    "<empty list>"
  ]
}
```

#### `ItemTable:glass.agentConversationPanes.6b63f415-4461-4d08-bb4f-dfcc0b8c88ef`

```json
{
  "version": "int",
  "tabAgentIds": [
    "list[1]",
    "str(len=36)"
  ],
  "activeTabId": "str(len=36)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/3`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:composer.thinkTime.turnEnds`

```json
[
  "list[24]",
  {
    "composerId": "str(len=36)",
    "endedAt": "int",
    "lastReplyId": "str(len=36)"
  }
]
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-11-30`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:vscjava.vscode-java-debug`

```json
{
  "VSCode.ABExp.FeatureData": {
    "features": [
      "list[28]",
      "str"
    ],
    "assignmentContext": "str(len=672)",
    "configs": [
      "list[1]",
      "dict"
    ]
  }
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-01`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-02`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:memento/mainThreadCustomEditors.origins`

```json
{
  "{\"viewType\":\"imagePreview.previewEditor\",\"key\":\"vscode.media-preview\"}": "str(len=36)",
  "{\"viewType\":\"vscode.videoPreview\",\"key\":\"vscode.media-preview\"}": "str(len=36)"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-03`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursor.update.idleRelaunchLastTry`

```json
{
  "version": "str(len=7)",
  "atMs": "int",
  "quits": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-07`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-08`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-09`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-10`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursorAuth/dpopConversionKey`

```json
{
  "source": "str(len=43)",
  "sealed": "str(len=953)"
}
```

#### `ItemTable:cursorAuth/dpopKey`

```json
{
  "type": "str(len=6)",
  "data": [
    "list[261]",
    "int"
  ]
}
```

#### `ItemTable:cursor/lastVisibleTeams`

```json
{
  "authId": "str(len=45)",
  "teams": [
    "<empty list>"
  ]
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-11`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursor.agentHost.daemonGateMirror`

```json
{
  "authId": "str(len=45)",
  "moveExec": "bool",
  "daemonLifecycle": "bool"
}
```

#### `ItemTable:cursor/lastGithubConnectedByAccount`

```json
{
  "authId": "str(len=45)",
  "connected": "bool"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-12`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-13`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-14`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-15`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-16`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursor/selectedDismissibleModelBadgeKeys`

```json
[
  "list[1]",
  "str(len=8)"
]
```

#### `ItemTable:branchMetadata.prUrl.v1`

```json
{
  "prUrl": "NoneType",
  "updatedAt": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-17`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursor/analyticsIdentityLink/google-oauth2|user_01KA14E9T3D5RAG081BVFNMDMG`

```json
{
  "sentAt": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-18`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-19`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-20`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-21`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:browserAutomation.history`

```json
[
  "list[265]",
  {
    "url": "str(len=71)",
    "title": "str(len=21)",
    "favicon": "str(len=57)",
    "visitCount": "int",
    "lastVisited": "int"
  }
]
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-22`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/4`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/5`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/6`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-23`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:molten.wslHostsGate`

```json
{
  "authId": "str(len=45)",
  "enabled": "bool"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-24`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:molten.cliFolderRoutingGate`

```json
{
  "authId": "str(len=45)",
  "enabled": "bool"
}
```

#### `ItemTable:commandPalette.mru.cache`

```json
{
  "usesLRU": "bool",
  "entries": [
    "list[1]",
    {
      "key": "str",
      "value": "int"
    }
  ]
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/7`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/8`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/11`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/14`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/15`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/17`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:cursor.startupMetrics.updateSnapshot/18`

```json
{
  "currentVersion": "str(len=7)",
  "isFirstLaunchAfterUpdate": "bool",
  "previousVersion": "str(len=7)"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-25`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-26`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-28`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-29`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-30`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:aiCodeTracking.dailyStats.v1.5.2026-12-31`

```json
{
  "date": "str(len=10)",
  "tabSuggestedLines": "int",
  "tabAcceptedLines": "int",
  "composerSuggestedLines": "int",
  "composerAcceptedLines": "int"
}
```

#### `ItemTable:agentsWindow.localDataRetentionGate`

```json
{
  "authId": "str(len=45)",
  "enabled": "bool"
}
```

#### `ItemTable:workbench.activity.pinnedViewlets2`

```json
[
  "list[9]",
  {
    "id": "str(len=23)",
    "pinned": "bool",
    "visible": "bool",
    "order": "int"
  }
]
```

#### `ItemTable:workbench.activity.placeholderViewlets`

```json
[
  "list[9]",
  {
    "id": "str(len=23)",
    "themeIcon": {
      "id": "str"
    },
    "name": "str(len=8)",
    "isBuiltin": "bool",
    "views": [
      "list[7]",
      "dict"
    ]
  }
]
```

#### `ItemTable:editorOverrideService.cache`

```json
[
  "list[29]",
  "str(len=18)"
]
```

#### `ItemTable:cursorHooks/lastPluginHooksLoad`

```json
{
  "hasHooks": "bool",
  "hasPromptHooks": "bool",
  "stamp": "str(len=70)"
}
```

#### `ItemTable:cursor.update.events`

```json
[
  "list[1]",
  {
    "type": "str(len=19)",
    "data": {
      "updateVersion": "str",
      "targetVersionStr": "str",
      "currentVersion": "str",
      "isBackgroundUpdate": "bool",
      "updateMode": "str",
      "updateModeSource": "str"
    },
    "os": "str(len=5)",
    "installerType": "str(len=4)",
    "recordedAtUnixMs": "int"
  }
]
```

## Blob metadata findings

### Cursor `agentKv:blob`

- Rows: **377617**
- Payload: **21.081 GB**
- Format counts: `{"json-text": 135324, "binary": 232748, "ascii-text": 9544, "empty": 1}`
- Size buckets: `{"1-16KB": 197771, "16-256KB": 69374, "<1KB": 83872, "256KB-1MB": 24712, ">=1MB": 1888}`
- Content-address check: 377617 matched SHA-256, 0 mismatched, 377617 checked.

### Cursor checkpoints, bubbles, headers, and agentHost

- Checkpoints: 1853 rows, 2.882 GB, formats `{"json-text": 1853}`
- Unique checkpoint payloads: 1116; extra duplicate rows: 737
- Bubbles: 188935 rows, 1.615 GB, formats `{"json-text": 188935}`
- Unique bubble payloads: 140109; extra duplicate rows: 48826
- `composerConvHeaders`: 732 rows, 0.098 GB, formats `{"json-text": 732}`
- `composerData`: 92 rows, 0.005 GB
- `agentHost` in `cursorDiskKV`: None rows, None GB

### What the categories represent

| Category | Interpretation | Confidence | Evidence |
|---|---|---|---|
| `agentKv:blob` | Content-addressed stored payloads used by agent/chat state. Likely tool outputs, file snapshots, or serialized context fragments. | High that they are content-addressed blobs if SHA-256 matches; medium on exact payload kinds | Key suffix is a 64-hex digest; SHA-256 comparison is reported above. Contents were not inspected. |
| `checkpointId` | Local agent checkpoints / workspace snapshots tied to a conversation. | High | Official docs describe local checkpoints that snapshot modified files; keys include composer IDs. |
| `bubbleId` | Individual chat/agent message records. | High | Key structure, row counts, and Phase 1 size distribution. |
| `composerConvHeaders` / `composerHeaders` | Conversation index and metadata. | High | Table/key names and small record sizes. |
| `agentHost` | Agent-host session metadata, anchors, and checkpoint indexes. | High for role as host metadata; medium for every subtype | Present in Cursor and Grok session DBs; Grok large sessions store many `agentHost:checkpoints` keys. |

Compression: format detection used magic bytes only. Gzip/zstd/zlib counts are listed above. Absence of those magics does not prove the payload is uncompressed application text.

## Duplication and reference analysis

- Cursor blobs referenced by scanned records, including `cursorDiskKV`, `ItemTable`, and `composerHeaders`: **10612** (0.652 GB).
- Cursor blobs with no 64-hex reference found in those scans: **367005** (20.43 GB).
- `cursorDiskKV`-only referenced blobs: **10612** (0.652 GB).
- Extra-table blob matches from `ItemTable`/`composerHeaders`: **0**.
- Dangling 64-hex references in `cursorDiskKV` with no matching blob key: **109085**.
- Extra-table dangling 64-hex values: **6**.
- Reference sources in `cursorDiskKV`: `{"composerRootWriterDiagnostic": 25, "composerData": 675, "bubbleId": 16847, "agentKv:blob": 103504, "agentHostImportMeta": 53}`

A blob with no 64-hex reference is **not** classified as orphaned. References may use another encoding, a binary pointer, or a path this scan did not decode.

- Grok unique blob IDs across sessions: **353575**
- Grok blob IDs present in more than one session: **72635**
- Blob IDs shared between Cursor `state.vscdb` and Grok sessions: **335296**

Shared blob IDs mean the same content-addressed key exists in more than one database. Because keys are content hashes when the SHA-256 check succeeds, a shared ID is evidence of duplicated payload storage across sessions or products.

### Largest cross-session overlaps

| Session A | Session B | Shared blob IDs | A blobs | B blobs |
|---|---|---:|---:|---:|
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `5a0c1434-2fb5-4d18-b311-e6dde8978448` | 66205 | 163084 | 66327 |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | 27864 | 163084 | 27865 |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | 27864 | 66327 | 27865 |
| `f7b303a9-d138-476d-970e-559cb4ef2e38` | `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 6328 | 18854 | 7811 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `3aae64ef-37a8-4ca9-b853-b982c417a940` | 37 | 126476 | 589 |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `84bd248d-03b4-4f24-857a-8f534cd152b2` | 35 | 163084 | 14353 |
| `84bd248d-03b4-4f24-857a-8f534cd152b2` | `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 25 | 14353 | 7811 |
| `f7b303a9-d138-476d-970e-559cb4ef2e38` | `84bd248d-03b4-4f24-857a-8f534cd152b2` | 24 | 18854 | 14353 |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `f7b303a9-d138-476d-970e-559cb4ef2e38` | 18 | 163084 | 18854 |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 10 | 163084 | 7811 |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | `84bd248d-03b4-4f24-857a-8f534cd152b2` | 8 | 66327 | 14353 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `bdadb329-ac30-44ca-b14f-33a89f25f186` | 7 | 126476 | 496 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `f28cac51-7e78-4553-a033-0b7a9390276c` | 6 | 126476 | 18854 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `2c76031f-00ad-4fb7-8127-516fe2e01876` | 6 | 126476 | 284 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `dc74007c-2d45-47d8-b650-7344aa7da646` | 5 | 126476 | 149 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `d149be08-5b68-49f9-bb34-09a94296a1aa` | 3 | 126476 | 1331 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `489a1fb1-76ca-4292-8a73-34806dff32e7` | 3 | 126476 | 597 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `08ee07ff-df91-4530-af3e-b836a5f8173e` | 3 | 126476 | 162 |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | `f9fdb7b1-3859-474e-bf0b-53924e892019` | 3 | 126476 | 189 |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | `f7b303a9-d138-476d-970e-559cb4ef2e38` | 3 | 66327 | 18854 |

### Largest Cursor conversations by referenced storage

| Composer | Checkpoints | Checkpoint size | Bubbles | Bubble size | Referenced blobs | Referenced blob size |
|---|---:|---:|---:|---:|---:|---:|
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | 649 | 1.723 GB | 64778 | 0.521 GB | 5091 | 0.322 GB |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | 377 | 0.69 GB | 32449 | 0.25 GB | 2764 | 0.185 GB |
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | 113 | 0.209 GB | 49085 | 0.424 GB | 2964 | 0.214 GB |
| `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | 167 | 0.161 GB | 13633 | 0.107 GB | 1475 | 0.119 GB |
| `f28cac51-7e78-4553-a033-0b7a9390276c` | 25 | 0.018 GB | 7175 | 0.115 GB | 798 | 0.008 GB |
| `f7b303a9-d138-476d-970e-559cb4ef2e38` | 59 | 0.018 GB | 7666 | 0.056 GB | 900 | 0.016 GB |
| `84bd248d-03b4-4f24-857a-8f534cd152b2` | 31 | 0.009 GB | 5716 | 0.066 GB | 376 | 0.009 GB |
| `6bda4cf9-69f2-492b-9cc9-d2500611b5ff` | 328 | 0.038 GB | 1469 | 0.013 GB | 0 | 0.0 GB |
| `bdadb329-ac30-44ca-b14f-33a89f25f186` | 3 | 0.0 GB | 183 | 0.002 GB | 32 | 0.048 GB |
| `d149be08-5b68-49f9-bb34-09a94296a1aa` | 7 | 0.0 GB | 477 | 0.014 GB | 58 | 0.017 GB |
| `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 27 | 0.006 GB | 2994 | 0.019 GB | 385 | 0.006 GB |
| `489a1fb1-76ca-4292-8a73-34806dff32e7` | 9 | 0.0 GB | 244 | 0.003 GB | 101 | 0.021 GB |
| `ce4824b6-1eed-468a-997d-b6067a24fc87` | 30 | 0.009 GB | 1767 | 0.012 GB | 263 | 0.003 GB |
| `4a981080-6f31-4b54-b531-089b82dd71ad` | 4 | 0.0 GB | 205 | 0.004 GB | 15 | 0.0 GB |
| `6b63f415-4461-4d08-bb4f-dfcc0b8c88ef` | 11 | 0.001 GB | 111 | 0.001 GB | 0 | 0.0 GB |
| `2c76031f-00ad-4fb7-8127-516fe2e01876` | 4 | 0.0 GB | 117 | 0.002 GB | 3 | 0.0 GB |
| `3aae64ef-37a8-4ca9-b853-b982c417a940` | 3 | 0.0 GB | 234 | 0.001 GB | 4 | 0.0 GB |
| `8695e1b4-1857-407b-9642-dd595009b92e` | 3 | 0.0 GB | 87 | 0.001 GB | 3 | 0.0 GB |
| `acbdc8bb-3b2d-411c-95b9-160bd1f4f051` | 1 | 0.0 GB | 78 | 0.001 GB | 1 | 0.0 GB |
| `08ee07ff-df91-4530-af3e-b836a5f8173e` | 0 | 0.0 GB | 67 | 0.0 GB | 1 | 0.0 GB |

Checkpoint and bubble payload hashes were compared within Cursor. Extra duplicate rows are exact payload copies, not merely similar records.

## Session comparisons

| Session | DB size | Created | Modified | Blob rows | Blob size | Checkpoints | Checkpoint size | Bubbles | Bubble size | ItemTable | Freelist | Unreferenced blobs |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48` | 11.2 GB | 2026-12-23 15:26:10 | 2026-12-31 13:04:15 | 126476 | 10.953 GB | 0 | 0 GB | 0 | 0 GB | 0.01 GB | 0.112 GB | 10.942 GB |
| `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9` | 7.792 GB | 2026-12-12 19:36:08 | 2026-12-24 14:05:50 | 163084 | 7.426 GB | 0 | 0 GB | 0 | 0 GB | 0.214 GB | 0.008 GB | 7.347 GB |
| `5a0c1434-2fb5-4d18-b311-e6dde8978448` | 2.013 GB | 2026-12-12 20:17:19 | 2026-12-24 14:05:50 | 66327 | 1.959 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 1.922 GB |
| `f7b303a9-d138-476d-970e-559cb4ef2e38` | 1.391 GB | 2026-12-22 10:28:14 | 2026-12-24 11:38:15 | 18854 | 1.361 GB | 0 | 0 GB | 0 | 0 GB | 0.008 GB | 0.004 GB | 1.36 GB |
| `f05337fb-73e6-4fd0-8e6c-e737449c0de4` | 1.166 GB | 2026-12-12 19:34:41 | 2026-12-12 19:35:10 | 27865 | 1.141 GB | 0 | 0 GB | 0 | 0 GB | 0.001 GB | 0.0 GB | 1.133 GB |
| `84bd248d-03b4-4f24-857a-8f534cd152b2` | 0.612 GB | 2026-12-21 04:43:26 | 2026-12-24 11:39:43 | 14353 | 0.58 GB | 0 | 0 GB | 0 | 0 GB | 0.019 GB | 0.0 GB | 0.578 GB |
| `f28cac51-7e78-4553-a033-0b7a9390276c` | 0.491 GB | 2026-12-23 14:37:22 | 2026-12-24 11:42:48 | 18854 | 0.462 GB | 0 | 0 GB | 0 | 0 GB | 0.002 GB | 0.009 GB | 0.459 GB |
| `3397c274-1ecb-4fd6-b74b-c5e50e2780fa` | 0.446 GB | 2026-12-21 22:17:06 | 2026-12-24 11:46:36 | 7811 | 0.43 GB | 0 | 0 GB | 0 | 0 GB | 0.006 GB | 0.003 GB | 0.429 GB |
| `ce4824b6-1eed-468a-997d-b6067a24fc87` | 0.124 GB | 2026-12-16 22:33:32 | 2026-12-23 08:03:33 | 5043 | 0.117 GB | 0 | 0 GB | 0 | 0 GB | 0.002 GB | 0.001 GB | 0.116 GB |
| `3aae64ef-37a8-4ca9-b853-b982c417a940` | 0.035 GB | 2026-12-25 11:18:42 | 2026-12-25 20:50:58 | 589 | 0.034 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.001 GB | 0.034 GB |
| `d149be08-5b68-49f9-bb34-09a94296a1aa` | 0.022 GB | 2026-12-24 10:41:38 | 2026-12-24 14:05:50 | 1331 | 0.02 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.02 GB |
| `bdadb329-ac30-44ca-b14f-33a89f25f186` | 0.009 GB | 2026-12-25 00:48:11 | 2026-12-25 01:11:58 | 496 | 0.009 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.009 GB |
| `4a981080-6f31-4b54-b531-089b82dd71ad` | 0.007 GB | 2026-12-31 12:25:12 | 2026-12-31 13:04:16 | 520 | 0.006 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.006 GB |
| `489a1fb1-76ca-4292-8a73-34806dff32e7` | 0.005 GB | 2026-12-24 11:50:44 | 2026-12-24 14:05:50 | 597 | 0.005 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.005 GB |
| `2c76031f-00ad-4fb7-8127-516fe2e01876` | 0.004 GB | 2026-12-24 08:12:27 | 2026-12-24 11:38:18 | 284 | 0.003 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.003 GB |
| `acbdc8bb-3b2d-411c-95b9-160bd1f4f051` | 0.002 GB | 2026-12-14 16:07:25 | 2026-12-14 16:07:50 | 231 | 0.003 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.003 GB |
| `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3` | 0.002 GB | 2026-12-20 03:17:36 | 2026-12-20 03:18:56 | 200 | 0.002 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `8695e1b4-1857-407b-9642-dd595009b92e` | 0.002 GB | 2026-12-14 05:18:47 | 2026-12-21 22:17:08 | 316 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `08ee07ff-df91-4530-af3e-b836a5f8173e` | 0.002 GB | 2026-12-25 11:32:26 | 2026-12-25 11:34:24 | 162 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `f9fdb7b1-3859-474e-bf0b-53924e892019` | 0.001 GB | 2026-12-25 11:32:26 | 2026-12-25 11:34:54 | 189 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `68985089-6ca4-416b-9206-4f71cb46cec6` | 0.001 GB | 2026-12-25 11:32:26 | 2026-12-25 11:34:20 | 188 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `dc74007c-2d45-47d8-b650-7344aa7da646` | 0.001 GB | 2026-12-24 05:27:05 | 2026-12-24 11:39:23 | 149 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `3c56544b-a8f1-4a8e-ae3f-85a9106b527b` | 0.001 GB | 2026-12-20 03:17:38 | 2026-12-20 03:52:53 | 222 | 0.001 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.001 GB |
| `d1775ffa-5969-434a-b901-03f8401778be` | 0.0 GB | 2026-12-12 19:35:19 | 2026-12-12 19:35:19 | 8 | 0.0 GB | 0 | 0 GB | 0 | 0 GB | 0.0 GB | 0.0 GB | 0.0 GB |

Large sessions are large because they store many content-addressed blobs. Phase 1 already showed the top 10 blobs are well under 1% of a large session.

Session `meta.json` key names only:

- `ba73e075-ebde-4f8c-b08a-4d37d8fb8e48`: `createdAtMs, isArchived, isUnread, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `a7f71a61-4f07-42ff-981d-d2a16fcd7ac9`: `createdAtMs, isArchived, isUnread, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `5a0c1434-2fb5-4d18-b311-e6dde8978448`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `f7b303a9-d138-476d-970e-559cb4ef2e38`: `createdAtMs, isArchived, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `f05337fb-73e6-4fd0-8e6c-e737449c0de4`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `84bd248d-03b4-4f24-857a-8f534cd152b2`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `f28cac51-7e78-4553-a033-0b7a9390276c`: `<unreadable>`
- `3397c274-1ecb-4fd6-b74b-c5e50e2780fa`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `ce4824b6-1eed-468a-997d-b6067a24fc87`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `3aae64ef-37a8-4ca9-b853-b982c417a940`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `d149be08-5b68-49f9-bb34-09a94296a1aa`: `<unreadable>`
- `bdadb329-ac30-44ca-b14f-33a89f25f186`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `4a981080-6f31-4b54-b531-089b82dd71ad`: `createdAtMs, isArchived, isUnread, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `489a1fb1-76ca-4292-8a73-34806dff32e7`: `createdAtMs, isArchived, isUnread, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `2c76031f-00ad-4fb7-8127-516fe2e01876`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `acbdc8bb-3b2d-411c-95b9-160bd1f4f051`: `createdAtMs, isArchived, isUnread, latestRootBlobIdHex, marksAtMs, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `f7cbf4c7-5262-4e9e-be9b-b036c3a138f3`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, updatedAtMs, workspacePaths`
- `8695e1b4-1857-407b-9642-dd595009b92e`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `08ee07ff-df91-4530-af3e-b836a5f8173e`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, updatedAtMs, workspacePaths`
- `f9fdb7b1-3859-474e-bf0b-53924e892019`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, updatedAtMs, workspacePaths`
- `68985089-6ca4-416b-9206-4f71cb46cec6`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, updatedAtMs, workspacePaths`
- `dc74007c-2d45-47d8-b650-7344aa7da646`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`
- `3c56544b-a8f1-4a8e-ae3f-85a9106b527b`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, updatedAtMs, workspacePaths`
- `d1775ffa-5969-434a-b901-03f8401778be`: `createdAtMs, isArchived, latestRootBlobIdHex, origin, schemaVersion, sessionId, title, updatedAtMs, workspacePaths`

Old sessions are not assumed disposable.

## Supported retention mechanisms

### Verified official documentation

- Grok saves every conversation to disk automatically, including prompts, responses, and tool calls. https://docs.grok.com/build/features/sessions
- `grok sessions delete <id>` permanently deletes a session. https://docs.grok.com/build/features/sessions and https://docs.grok.com/build/cli/reference
- `grok export <id> [file]` exports a transcript as Markdown. `/export` is also documented for the TUI. https://docs.grok.com/build/features/sessions and https://docs.grok.com/build/modes-and-commands
- `/compact` compresses conversation history to reclaim context window. This is a model-context operation; the docs do not say it shrinks on-disk session databases. https://docs.grok.com/build/features/sessions
- `/rewind` truncates later conversation turns. The docs do not say it deletes stored blobs. https://docs.grok.com/build/features/sessions
- Agent checkpoints snapshot modified files locally and are separate from Git. Restoring a checkpoint reverts files only. https://docs.grok.com/build/agents-window/agent/overview
- Closing a side chat archives it and does not delete the conversation. https://docs.grok.com/build/agents-window/help/ai-features/side-chats
- Shared transcripts can be deleted from the dashboard on Teams/Enterprise plans. That is a shared-link control, not local `state.vscdb` cleanup. https://docs.grok.com/build/agents-window/help/ai-features/shared-transcripts
- Cloud-agent SDK `archive` / `delete` apply to cloud agents, not local desktop session databases. https://docs.grok.com/build/agents-window/sdk/python

### Staff or secondary sources, not official product docs

- Editor History → Delete is described by staff as removing messages, checkpoints, and diffs. https://forum.cursor.com/t/how-to-remove-local-archived-chats/158574
- Agents Window currently offers Archive rather than per-chat Delete. https://forum.cursor.com/t/delete-session-chat-in-grok-build/181040
- `Developer: Delete Old Chats…` and `Developer: GC Agent KV Blobs` are staff-described cleanup commands. The same staff post says there is no automatic retention setting yet.
- Archive hides chats; archived chats remain on disk according to staff/secondary writeups.

These forum statements were not re-tested in this investigation.

### What official docs do not confirm

- Whether deleting a Grok CLI session also removes `~/.grok/agent-host-daemon/sessions/<id>/session.sqlite`.
- Whether desktop Agents Window archive or editor Delete removes associated `agentKv:blob` rows.
- Any automatic disk-retention setting for local Cursor/Grok Build chat storage.
- A documented one-click export of the local SQLite blob store.

## Recommendations

### A. Safe investigation opportunities

- Keep reviewing this report and the metrics JSON.
- Export important chats/sessions before any later cleanup.
- Compare conversation IDs in the tables above with chats you still need.
- Re-run this read-only inspection after a natural app exit if sizes change.

Confidence: high that further read-only inspection is safe.

### B. Potentially safe cleanup options

| Option | Estimated recovery | Confidence | Notes |
|---|---|---|---|
| Review then run staff-described `GC Agent KV Blobs` | up to 20.43 GB only if unreferenced blobs are truly unused | Low | Official docs do not describe this command. Unreferenced is not proven orphaned. Do not run it in this phase. |
| Delete selected old chats through the app, then GC blobs | depends on chosen chats; largest conversations are listed above | Medium | Loses those conversations. Export first. Blob reclamation after chat delete is not officially documented. |
| `grok sessions delete <id>` for a reviewed session | up to that session's DB size | Medium | Officially documented for the CLI. Whether the desktop `session.sqlite` store is the same object is unverified. |
| Archive unused chats | little or no disk recovery | High | Official side-chat docs say close/archive does not delete the conversation. |
| `/compact` | context-window relief, not proven disk recovery | High that it is documented; low that it frees the 52 GB | Docs describe context compaction, not database cleanup. |

### C. Risky or unsupported methods

- Manually deleting `state.vscdb`, `session.sqlite`, WAL, or SHM files.
- Direct SQL `DELETE` of `agentKv` / `bubbleId` / `checkpointId` rows.
- VACUUM as a first step. Freelist space is tiny, so VACUUM alone will not recover the tens of gigabytes.
- Treating old sessions as disposable solely because of age.

Confidence: high that these methods are unsupported or destructive.

### D. Prevention

- Prefer new chats for new tasks instead of indefinitely extending one agent session.
- Export and then delete finished investigations through supported UI/CLI controls.
- Watch `state.vscdb` and `.grok\agent-host-daemon\sessions` sizes after long agent runs.
- Avoid storing large generated artifacts only inside chat history.
- Do not rely on Archive to reclaim disk.

## Remaining unknowns

- Exact payload taxonomy inside each blob: tool output vs file snapshot vs model context.
- Whether every live reference uses a 64-hex digest.
- Whether desktop Grok session deletion removes the corresponding `session.sqlite` file.
- How much space `GC Agent KV Blobs` would actually reclaim on this machine.
- Whether Cursor and Grok intentionally share blob IDs or independently stored the same payloads.
- Whether checkpoint payloads inline file contents or only point at blobs.

## Central question

Ordinary coding-agent sessions become tens of gigabytes because the local stores keep a large content-addressed blob corpus plus checkpoints and message records for long-running agent work. The growth is live retained history and tool/checkpoint payloads, duplicated in part across Cursor and Grok session databases, not SQLite free space.

