# Proof and contract gate (policy before implementation)

Status: policy/architecture note, 2026-12-28. ClearText has adopted formal proofs and contracts as a
direction (2026-12-21) but **does not yet claim any program is proved**. This note fixes the gate
rules before the proof stage is implemented, borrowing the fail-closed pattern from Blood's
`VerifiedUnit` gate.

## Rules

1. **A proof is checked, not produced by the compiler.** A separate small kernel checks the proof
   obligations; the compiler that produced the obligations is not the trust anchor. A successful
   `cleartext compile` or a passing test is never a proof.
2. **A token gates emission of proved claims.** When a proof stage lands, the IR/backend accepts a
   verified product object (minted only by the checker for a checked obligation and named contract),
   not a raw IR plus a boolean. There is no public API to construct the verified product directly.
3. **No bypass flag.** There must be no `--no-prove`, `--unproved`, `--assume`, or environment
   switch that makes an unproved claim count as proved. An unproved obligation stays unproved and
   the function stays `unverified`/`tested`.
4. **Fail closed and order checks.** Validate the contract/tables before the proof obligation;
   structural checks before semantic checks; a forged or malformed proof must fail even when the
   unproved path would be feasible.
5. **Explicit trust boundary.** Every proved claim names its trusted layers: source
   parser/transpiler, Python runtime, stdlib helpers, library schemas, and (when applicable) the
   backend. Proofs cover the stated model, not the Python interpreter or third-party libraries.
6. **Opt-in and partial.** Programs without contracts keep working and are labelled unverified.
   Contracts are specifications, not runtime guards; they are not emitted as executed checks.
7. **No solver dependency in the compiler.** Keep the production checker small and deterministic;
   external SMT/solver tools may be used only offline as differential soundness oracles.

## Current state (2026-12-28)

- Contracts are a design direction; no grammar/IR contract clause is implemented yet.
- The compiler has no `--no-prove`/`--assume` option; this is locked by
  `tests/test_proof_gate.py` (CLI parser option audit).
- `docs/compiler-architecture.md` lists the stages; the proof stage will be added as its own
  module/stage when implemented, not bolted onto the emitter.
- See the PKB decision note `30-projects/cleartext-re/2026-12-21-adopt-formal-proofs-and-contracts.md`
  for the staged plan (contracts → obligation format → separate kernel → `cleartext prove`).

## Tests to add with the implementation

- checker produces a token only for a checked obligation; emitter rejects raw IR;
- forged/unproved claim fails in check mode;
- no bypass flag in the CLI parser;
- proof claims name the trusted layers in the output;
- a test-only oracle, if added, is not importable from the production checker path.
