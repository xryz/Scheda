# ClearText Language Design Decisions (Accepted)

Status: accepted direction for next implementation slices  
Updated: 2026-05-26

This document translates open whitepaper design questions into concrete decisions and implementation targets.

## 1) Execution Model

Decision:
- Dual mode.
- Default behavior remains transpile-to-Python and run in interpreted Python.
- Explicit compile/build/package path is supported for reproducible distribution.

Options reviewed:
- Runtime-only transpile/run:
  - Advantages: simplest user flow, quickest iteration.
  - Disadvantages: weak packaging/deployment story.
- Dual mode:
  - Advantages: preserves fast iteration and adds production path.
  - Disadvantages: more CLI/build surface.

Picked:
- Dual mode.

## 2) Type System Direction

Decision:
- Keep gradual typing via contract-driven checking (current direction).

Options reviewed:
- Dynamic-only:
  - Advantages: less upfront friction.
  - Disadvantages: higher runtime error rate, weaker diagnostics.
- Gradual/contracts:
  - Advantages: stronger correctness, explicit intent, better tooling.
  - Disadvantages: additional rules and diagnostics surface.

Picked:
- Gradual/contracts.

## 3) Keyword Roles (`using`, `use`, `Export`)

Decision:
- Split role keywords:
  - `using` for library/schema contracts.
  - `use` for ClearText module imports.
  - `Export` for module export surface.

Options reviewed:
- Single import keyword:
  - Advantages: fewer keywords.
  - Disadvantages: overloaded meaning, lower clarity.
- Split keywords:
  - Advantages: explicit intent, cleaner diagnostics.
  - Disadvantages: one additional keyword to learn.

Picked:
- Split keywords.

## 4) Project Dictionary/Packages Manifest

Decision:
- Add a project-wide manifest file for dictionaries and libraries.

Purpose:
- Centralize shared vocabulary references.
- Make symbol resolution reproducible.
- Define scope and source of non-core words.

Options reviewed:
- No manifest:
  - Advantages: lower setup overhead.
  - Disadvantages: weak reproducibility, drift in large projects.
- Manifest file:
  - Advantages: deterministic resolution, scalable team workflows.
  - Disadvantages: one extra configuration file.

Picked:
- Manifest file.

## 5) Ambiguity Policy

Decision:
- Strict ambiguity rule.
- If a word maps to multiple definitions, unqualified use is an error.
- Author must qualify with namespace/library prefix.

Options reviewed:
- First match wins:
  - Advantages: less typing.
  - Disadvantages: hidden behavior, brittle refactors.
- Ambiguity error + explicit qualification:
  - Advantages: deterministic and readable.
  - Disadvantages: occasional extra qualifiers.

Picked:
- Ambiguity error + explicit qualification.

## 6) Resolution Precedence (Locked Order)

The following order is now the intended resolver order:

1. Local scope (current file/module definitions and variables).
2. Explicitly namespaced references.
3. Project/module dictionary entries.
4. Declared third-party dictionaries/libraries.
5. Declared first-party dictionaries/libraries.
6. Core/stdlib contracts.
7. Undefined-word error.

Note:
- Item 4 and 5 are intentionally swapped per accepted direction.

## 7) Dialect Handling

Decision:
- Start with explicit dialect mode selection.
- Add auto-detection only after behavior is stable.

Picked:
- Explicit mode first.

## 8) Runtime Safety

Decision:
- Move toward capability/permission-driven runtime policy for sensitive operations.

Picked:
- Capability model (not open runtime by default).

## Proposed Manifest: `cleartext.packages.toml`

Candidate location:
- Project root: `cleartext.packages.toml`

Candidate shape:

```toml
schema_version = "1"

[resolver]
precedence = [
  "local",
  "explicit_namespace",
  "project_dictionary",
  "third_party",
  "first_party",
  "core_stdlib",
]
ambiguity_policy = "error"
undefined_policy = "error"

[project_dictionary]
path = "dictionaries/project.toml"

[[dictionary]]
name = "personal_quality_terms"
namespace = "personal.quality"
kind = "personal"
path = "dictionaries/personal_quality_terms.toml"

[[dictionary]]
name = "vendor_automation_terms"
namespace = "vendor.automation"
kind = "third_party"
path = "dictionaries/vendor_automation_terms.toml"

[[dictionary]]
name = "org_manufacturing_terms"
namespace = "org.manufacturing"
kind = "first_party"
path = "dictionaries/org_manufacturing_terms.toml"
```

Dictionary entry rule:
- Any word/phrase not defined in local scope, core/stdlib, or declared dictionaries is an undefined-word error.

Ambiguity rule:
- If two or more definitions exist for the same word/phrase at the same effective precedence step, resolution fails with an ambiguity error.
- User must qualify the reference with namespace.

## Initial Implementation Slices

1. Add manifest loader and validation (`cleartext.packages.toml`).
2. Add resolver precedence engine with deterministic tie handling.
3. Add ambiguity diagnostics with suggested namespace-qualified forms.
4. Add undefined-word diagnostics pointing to candidate dictionaries.
5. Add CLI inspection:
   - `cleartext resolve-word "<phrase>" --json`
   - `cleartext packages --json`
