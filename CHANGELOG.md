# Changelog

All notable changes to this project are documented in this file.
- Library: `stdlib` group 2 binary helpers - read file as bytes, write bytes to file, bytes from text, text from bytes, hex from bytes, bytes from hex, little endian bytes/integer, byte value, signed byte value (byte buffers are represented as Cleartext lists of 0..255 integers).
- Library: `stdlib` group 3 - parse toml text, toml text from value (nested tables, primitives, arrays; no arrays-of-tables), matches/full matches/find/replace regular expression, glob match, glob paths matching.
- Library: `stdlib` group 4 - change file mode/owner, user/group id lookup, file owner/group id, lock file/unlock file (flock), start task/wait for task (threading with callback references), send signal, install signal handler, connect tcp/tls, send/receive text on socket, close socket.
- Core language: `#` comments in core syntax (full-line and inline, quote-aware so `#` inside strings is kept). Generated Python wraps function bodies so runtime errors name the function and ClearText line, and interop-call errors include the call line:column.\r\n- Library: `stdlib` - listen tcp, accept connection, socket local port, set socket timeout, peer address; directory snapshot and changed paths between (watch-tick helpers).\r\n- Library: `stdlib` - kernel inotify watch bridge (`watch directory`, `poll watch`, `close watch`) via embedded library `python_helpers` (ctypes inotify_init1/add_watch, select with timeout; generated output stays standalone).\r\n- Library: `stdlib` - `run tasks together` (asyncio.gather over callback references running in worker threads via embedded library `python_helpers`; generated output stays standalone).
\r\n- Library schema: optional `python_helpers` code emitted into generated Python when the library is used (keeps `.ct` output standalone).
- Language: checked `byte` type (0..255). Byte arithmetic promotes to integer; storing/passing/returning out of range raises a runtime error with function and line; `byte` params accept integer arguments and are range-checked at entry.\r\n
## Unreleased

- Transpiler: module story, first slice. Imports of `os`, `sys`, `re`, `time`, `json` are translated instead of refused: module aliases (including `import os.path`, `import json as j`) and `from <module> import <name>` bindings map to stdlib helpers with Python's argument order preserved (`re.search(pattern, s)` -> `search regular expression using s, pattern`; `os.path.join` -> `path join` / `path join three`; `json.dumps` -> `json text`; `time.time()` -> `unixtime`, `time.sleep` -> `sleep seconds`, `time.monotonic` -> `monotonic`; `os.getenv` / `os.environ.get` 1- and 2-arg -> `environment variable raw` / `environment variable or`; `os.getpid` -> `pid`; `os.path.exists`/`isfile`/`isdir`/`basename`/`dirname`/`abspath`; `sys.exit` -> `finish with status`; `sys.argv` -> `argv`). Untranslated functions in a translated module are still refused. `type(x).__name__` / `.__module__` lower to `type name` / `type module`.
- Library: `stdlib` gained 19 Python-module helpers (unixtime, json text, json value from text, search/match/full match/find all/escape regular expression, environment variable raw/or, pid, path join, path join three, path exists, path is file, path base name, path directory name, absolute path, argv) -> 98 functions; `reverse` gained `type name`, `type module` -> 112 functions.
- Measured (non-test harness, 2,935 files): transpile-clean 137 -> **141**, **compile-OK 141/141 (100%)**, findings 59,957 -> **59,547**. 560 core tests green.
- Transpiler: calling a function parameter or a variable that holds a `callback` (lambda bindings, function parameters) lowers to `invoke callback using <name> and [args]` instead of being refused; the reverse helper calls the Python function object (`({arg0})(*{arg1})`). Walrus conditions follow with `check any using [target]` so the truthiness test type-checks. `reverse` 109 -> 110 functions; 557 core tests green.
- Measured (non-test harness, 2,935 files): transpile-clean **137**, **compile-OK 137/137 (100%)**; findings 57,284 -> **59,957** (files that used to stop at a parameter call now lower further and report the next unsupported shape).
- Transpiler: `isinstance` type tuples now map through `is float` / `is set` / `is tuple` / `is bytes` (the helper map previously knew only str/dict/list/int/bool, so `isinstance(v, (int, float))` was refused); a `while` test too complex for the direct condition form is wrapped as `Repeat while true:` + prelude + `If <cond>:` / `Otherwise: break.` (402 while statements in the harness); `sorted(..., key=..., reverse=...)` lowers to `sorted items by` / `sorted items descending by` with a `callback` argument, `max`/`min` with `key=` to `largest item by` / `smallest item by`, and `tuple(x)` to `tuple from`.
- Library: `reverse` gained `is float`, `is set`, `is tuple`, `is bytes`, `sorted items by`, `sorted items descending by`, `largest item by`, `smallest item by`, `tuple from` (100 -> 109 functions).
- Measured (non-test harness, 2,935 files): transpile-clean 136 -> **137**, **compile-OK 137/137 (100%)**, findings 57,922 -> **57,284**. 556 core tests green.
- Transpiler: import honesty. A *used* import — top level or function-local — whose module attributes, or imported names, are not translated is now reported as unsupported instead of emitting an undefined ClearText name (`Imported module attributes are not translated: json.`, `Imported names are not translated: json.`); function-local imports are scanned; calling a function parameter is refused (`Calling a function parameter is not supported in transpile subset.`). Non-test harness scan: 136 transpile-clean, **136 verified-compilable (100%)**; the raw clean count fell from 179 because 43 files that previously carried undefined names are now refused.
- Core language: the type checker merges `If`/`Otherwise`, `Try`, `With` and loop-block environments back into the enclosing scope after the block, so a variable `Set` inside a branch or loop stays typed and visible after it (Python-like; the `With` binding name and loop item names still do not escape). `+` accepts `object`/`unknown` on one side when the other side is string-like; equality compatibility treats `object` as compatible, like `unknown`.
- Transpiler: If-expression targets are pre-initialised with `nil` so the assignment is visible after the branch; `.append(x)` on a name lowers to `list with` rebinding; `getattr` lowers to `attribute of` / `attribute of or`; `dict.fromkeys` to `map from keys`; `object()` to `blank`; `sorted(..., reverse=True|False)` to `sorted items descending` / `sorted items`; a local function used as a value becomes `callback <name>`; `type(x) is/==/is not/!= T` conditions lower to `is <type> using x` (negated as `... is equal to false`); `str.format` on a constant or module-constant template lowers to the f-string form; keyword-only defaults are filled at call sites.
- Library: `reverse` gained `attribute of`, `attribute of or`, `map from keys`, `blank`, `sorted items descending`; `item at` accepts any index type (not just number).
- Transpiler: `transpile-python --verify` (and `transpile_python_source(..., verify=True)`) compiles the generated ClearText and reports a compile failure as an unsupported pattern. Non-test harness scan: 179 transpile-clean, **119 verified-compilable**.
- Transpiler: Python string methods lower to reverse helpers (`strip`/`lstrip`/`rstrip` with and without chars, `lower`, `upper`, `split`, `replace`, `find`, `rfind`, `join`, `startswith`, `endswith`); `round`, `enumerate`, `zip`, `next`, `setattr` map to reverse; bare builtins used as values (`type=int`) become local helper functions plus `callback`; a call used as a truthy condition is hoisted to a `__ct_cond_` temp; the `is`/`not in`/`None`-compare prelude branches respect the nesting-hazard rule; `halt using` hoists a complex message to a temp.
- Library: `reverse` gained 16 helpers (`trim text`, `lowercase text`, `uppercase text`, `text starts with`, `text ends with`, `strip start`, `strip end`, `strip start chars`, `strip end chars`, `strip chars`, `split whitespace`, `find text last`, `round number`, `indexed items`, `zipped items`, `next item`); `differs` / `at most` / `at least` accept `unknown` operands (string inequality); `text starts with`/`text ends with` accept unknown operands.
- Core language: return-type inference treats a mix of `object` (`nil`) and another type as `unknown` instead of a "consistent type" error (gradual `str | None` returns).
- Core language: functions can read module-level `Set` variables (the function env starts from the module env; a local `Set` still shadows). `Repeat` accepts an `unknown`-typed loop source.
- Parser: a method argument list (`method ... with a, name as value`) is no longer read as comma composition.
- Library: `reverse` gained `either value` / `both value` (operand-preserving `or`/`and`), `to integer` / `to number` / `to boolean`, `is text` / `is map` / `is list` / `is integer` / `is number` / `is boolean`, `largest of`, `smallest of`, `absolute of`, `sorted items`.
- Transpiler: an expression containing an operator or a nested call is hoisted through a prelude temp before it goes inside a call argument, receiver, subscript or f-string part (fixes wrong precedence: `add(1, 2 * 3)` used to compile as `(add(1,2)) * 3`); `a or b` / `a and b` in value position lower to `either value` / `both value`; truthy conditions lower to `check any using [x]`; `int`/`float`/`bool`/`max`/`min`/`abs`/`sorted`/`frozenset` and `isinstance` map to reverse helpers; `dict(k=v)` emits a map literal; the `If`-expression result temp is initialised before the branch.
- Core language: `unknown` is accepted as a declared parameter type (`expect value as unknown.`) - any argument value is accepted and operations type-check through the same gradual rules as library `unknown` results. This is what `transpile-python` emits for untyped Python parameters.
- Library: `reverse` `slice of` takes any sequence (text or list) with `unknown` bounds; `nil` is an open bound (`slice of using text and nil and 3`).
- Transpiler: Python slice subscripts lower to `slice of` — open bounds become `nil`, negative or compound bounds go through `__ct_sub_<line>_<col>_lo/hi` prelude temps, a step other than 1 is refused. Leading- and trailing-underscore function names stay verbatim (`To _get_row:`) instead of becoming an invalid leading-space name.

## Unreleased

- Core language: `Otherwise with name:` on `Try` binds the caught exception message as a string variable in the handler block.
- Library: `stdlib` gained CodexOS ledger group 1 helpers - sha256 of text/file, delete file, make/remove directory, copy file, rename path, append text to file, file size/modified seconds/mode, path is directory, run command (stdout/stderr/code map), json text from value, post text to url (with headers), timestamp, sleep seconds, monotonic, environment variable / set environment variable, stdin, finish with status.
- Core language: `Repeat while <condition>:` loops with `break.` and `continue.` (parser, type checker, IR, compiler, and Python-source transpiler mapping of `while`, `break`, `continue`).
- Library: `reverse` schema added (C integer/bit/width/boolean/text/collection primitives) for the cleartext-re extension; `stdlib` gained `command line arguments` and `write text to file`.
- Core language: zero-parameter functions can be called by bare name in expressions (`answer`);
  type checker, IR lowering (local variable/parameter shadowing respected), and unused-function
  warning collection updated.
- README development history corrected (Codex at the start, some Claude Code, now the Hermes cabinet/PKB with DeepSeek running the sessions).

## v0.7.0-beta.1 - 2026-05-27

Public beta baseline:

- Standard syntax coverage expanded and regression-protected.
- Parser/compiler/type-checker hardening across interop and composition flows.
- Schema-driven library coverage expanded, including serial trust/attestation and artifact metadata workflows.
- Curated examples expanded across foundations, literals, and interop domains.
- RC gate evidence captured and aligned in project docs.

Contributor and release readiness:

- Public beta contract documentation added.
- Contributor onboarding and project process docs added.
- Migration policy and beta feedback process documentation added.
- CI workflow added for `ruff` + `pytest` on push/pull request.

Release publication:

- Tag published: `v0.7.0-beta.1` on 2026-05-28.
- GitHub prerelease: `https://github.com/xryz/ClearText-Lang/releases/tag/v0.7.0-beta.1`.
