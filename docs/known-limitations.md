# Known limitations (pre-alpha)

Measured on 2026-12-26/27 against `/opt/hermes-agent` (2,935 non-test Python files), compiler
`0.7.0b1`:

- **Project compile coverage:** 738 compile OK, 11 cyclic-import failures of 749 attempted (98.5%);
  2,179 files skipped because their import closure exceeds 25 modules; 8 deliberate refusals
  (`compile`/`exec`). Snapshot v34 (2026-12-26) is recorded in the cabinet gap list and the
  `cleartext-tools` dashboard.
- **The 11 failures** are the `hermes_constants -> hermes_dir_acl` cycle (and its local-import
  closure); the transpiler refuses cyclic project-module imports rather than guessing an order.
- **Controlled-English subset:** unsupported Python constructs are refused, not approximated. See
  `docs/public-beta-standard-dialect.md` and `docs/migration-policy.md`.
- **Python runtime dependency:** generated mains import `cleartext.runtime`; a peer must have the
  matching `cleartext` package installed. The release installer and pinned environment provide it.
- **No native backend:** ClearText emits Python; native execution is not a claim. Blood's native
  performance is a point of comparison, not a ClearText feature.
- **Windows:** the development setup is PowerShell-oriented, but release installation is verified
  on Linux/macOS; Windows release installation is experimental until tested.
- **Tooling coverage:** `cleartext run-examples` passes its curated example set; `run-examples
  examples --json` on the full tree reports 90 examples, 57 passed, 33 skipped, 0 failed.
- **No telemetry:** the compiler sends no usage data and performs no update checks. Version pinning
  and updates are explicit.

These are measured limits, not a roadmap promise. Fixes that lift a limit are reported as slices in
the changelog; a rising finding count after a barrier is lifted is expected and disclosed.
