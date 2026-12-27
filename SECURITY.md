# Security and trust boundary

ClearText is **early pre-alpha** (`v0.7.0b1`). It is not a production security boundary and has no
backward-compatibility promise before 1.0.

## What ClearText is intended to protect

- **Deterministic source checking:** only source accepted by the grammar, type system, and loaded
  library contracts is compiled; unsupported patterns are refused with diagnostics rather than
  approximated.
- **Readable output:** generated Python is a thin main importing the shared `cleartext.runtime`
  prelude; generated files state where they came from and are reproducible from the pinned
  compiler version.
- **Library contracts:** library schemas declare parameter and return types; unsafe or unsupported
  interop is rejected or explicitly guarded.
- **Proof/contract work:** the formal-proof and contract notes in `docs/` record the model and its
  trust boundary. Proofs cover the stated model, not the entire Python runtime or third-party
  libraries.

## What it does not protect

- **Not a sandbox.** Generated Python runs with the full privileges of the Python process. ClearText
  does not isolate filesystem, network, environment, subprocess, or native-library access.
- **No audited cryptography.** ClearText does not provide an audited cryptographic implementation
  or TLS stack; do not use it as your security boundary.
- **Third-party code and Python libraries** are outside ClearText's checks. `interop_module`
  imports and `module function` calls execute ordinary Python code.
- **The Python interpreter, pip/uv, and the operating system** are trusted components.
- **Not all Python is accepted.** The transpiler refuses unsupported patterns by design; a refusal
  is not a vulnerability, and a successful compile is not a proof of semantic equivalence to an
  arbitrary Python program.
- **Pre-alpha APIs and syntax may change** until 1.0. See `docs/migration-policy.md`.

## Reporting a security issue

Please do not open a public issue for a suspected vulnerability. Contact the maintainers privately
(through the security contact on the public repository once it exists) with a minimal reproducer,
the compiler version (`cleartext --version`), and the output you expected versus observed. We will
record the issue and coordinate a fix before disclosure.

## Release verification

Release artifacts are published with `SHA256SUMS.txt` and immutable tags. Verify a download before
installing:

```sh
sha256sum -c SHA256SUMS.txt
```

The installer (`scripts/install.sh`) verifies the wheel hash against `SHA256SUMS.txt` fail-closed
before installing anything.
