# Public Beta Standard Dialect

Status: `v0.7.0-beta.1` public beta contract  
Audience: contributors and early builders

This document defines the Standard ClearText dialect we treat as stable for public beta.

## Beta promise

- The Standard syntax below is the contract for beta contributions.
- Additive changes are allowed if they do not break current syntax or examples.
- Breaking syntax changes require an explicit proposal and migration plan.

## Standard statements

- `using library.`
- `using library@version.` or `using namespace@version.`
- `use module.path.`
- `Export function name.`
- `Set name to expression.`
- `Show expression.`
- `To function name:` with `expect` and `return`
- `If expression:` with optional `Otherwise:`
- `Try:` with required `Otherwise:` (or `Otherwise with name:`, which binds the caught message as a string); multiple handlers may use `Otherwise on expression:` or `Otherwise on expression with name:` with the final `Otherwise:` as the fallback
- `With expression as name:`
- `Repeat for each item in collection:`
- `Repeat while condition:` with `break.` and `continue.` inside any Repeat block

## Standard expressions

- string, integer, float, boolean literals
- list and map literals
- record-style map literals
- map field access with bracket syntax
- property access and method calls on object values
- callback references
- arithmetic and comparison phrase operators
- function calls with positional and named arguments
- bare-name calls to zero-parameter functions

## Composition guidance

Many composition forms are currently accepted. For beta docs and examples, canonical style is:

- explicit chained calls in readable sentence form, or
- indented chain blocks using `->` step delimiters.

## Error and diagnostics contract

Public beta keeps these diagnostics behaviors stable:

- source-span based errors with caret excerpts
- machine-readable JSON error envelopes
- strict warning mode exit behavior
- deterministic compile/validate metadata fields

## Out of beta contract

The following are intentionally not part of the public beta language contract:

- multi-dialect promises
- speech/dictation interaction layers
- reverse transpilation as a required user path
- automatic dialect detection


**Checked byte type.** `expect b as byte.` declares a 0..255 value. Arithmetic on a byte promotes to `integer`; storing a value outside 0..255 back into a byte raises a runtime error naming the function and line. Functions whose returns are all byte-typed return `byte`.
