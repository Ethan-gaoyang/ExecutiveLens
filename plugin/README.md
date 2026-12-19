# ExecutiveLens · local Codex integration

Start in the unpacked project root after following the main README. The host needs the local workspace even when the plugin has been installed. With a recent Codex CLI the commands below make a disposable installation inside this repository. Omit the export in your own shell only if you intend to modify the normal Codex configuration.

```sh
mkdir -p .runtime/plugin-demo
export CODEX_HOME="$PWD/.runtime/plugin-demo"
codex plugin marketplace add "$PWD" --json
codex plugin add executivelens@lens-course --json
codex plugin list --json
```

An isolated home has no model login. Installation and CLI execution do not require one. A live chat invoking a skill requires an authenticated Codex host. Open the project root as the workspace and invoke the skill from the host picker. The plugin contains seven instruction files. The local Python controller owns persistence, numerical checks and access decisions. Only run monitor when SEC contact is intended. Never use confidential positions with a model host.

| Skill | Shared operation | Typical use |
|---|---|---|
| el-init | init | Check NAV, watchlist and signed weights |
| el-research | research policy --full | Route the simulated scenario or a registered filing |
| el-monitor | monitor | Refresh SEC metadata |
| el-guidance | guidance AMD | Inspect dated guidance pairs |
| el-stress | stress | Check the signed shock and coverage |
| el-review | review | Inspect review state and unresolved findings |
| el-evo | evo evaluate | Compare the alternate calibration window |
