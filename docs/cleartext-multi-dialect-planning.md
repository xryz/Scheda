# ClearText Multi-Dialect Planning
## Standard, Short, and Dictated ClearText

Status: Planning Draft  
Target: Post-v0.6.1 roadmap

---

# Overview

A long-term direction for ClearText is supporting multiple **dialects** or semantic input surfaces that compile into the same semantic AST and runtime model.

The goal is not multiple incompatible syntaxes.

The goal is:

> **one execution model, many expression surfaces**

This allows ClearText to adapt naturally to:

- writing detailed programs
- quickly jotting shorthand
- speech-to-text dictation
- AI-assisted generation
- domain-specific vocabulary packs

All dialects normalize into the same internal semantic representation.

---

# Core Architecture

```text
Short ClearText
Dictated ClearText
Standard ClearText
Domain Packs / Schemas
        ↓
Semantic Normalization
        ↓
Semantic AST
        ↓
Schema Resolution
        ↓
Runtime Binding
        ↓
Python / Future Backends
```

Each dialect is a different way to express the same intent.

---

# 1. Standard ClearText

Primary dialect.

Focus:

- readability
- documentation
- onboarding
- AI generation
- team review

Example:

```cleartext
create linear space from 0 to 10 with 100 values

for each value in sequence
    print value
```

Characteristics:

- most explicit
- easiest to teach
- canonical docs/examples
- strongest semantic clarity

---

# 2. Short ClearText

Keyboard-optimized shorthand.

Focus:

- fast typing
- prototypes
- notes
- experienced users

Example:

```cleartext
linspace 0..10 count 100

for value in seq
    print value
```

or

```cleartext
seq = linspace 0..10 x100
each seq -> print
```

Design principles:

- preserve semantic clarity
- reduce filler words
- predictable abbreviations
- minimal punctuation
- easy expansion into Standard dialect

Examples:

| Standard | Short |
|---|---|
| create linear space | linspace |
| mean of csv column | csv mean |
| request url as text | get text |
| open serial connection | serial open |
| generate html chart | chart html |

Potential roadmap:

- alias dictionary
- shorthand parser
- formatter to expand into Standard
- linting rules

---

# 3. Dictated ClearText

Speech-to-text optimized dialect.

Focus:

- voice input
- accessibility
- hands-free workflows
- mobile devices
- AI voice systems

Example spoken:

> “Create a linear space from zero to ten with one hundred values”

Parsed:

```cleartext
create linear space from zero to ten with one hundred values
```

Example spoken:

> “Read table from csv sales dot csv”

Parsed:

```cleartext
read table from csv sales.csv
```

Example spoken:

> “For each row in table if amount is greater than one hundred print customer name”

Parsed:

```cleartext
for each row in table
    if amount greater than one hundred
        print customer name
```

Design principles:

- minimal punctuation
- resilient grammar
- optional spoken keywords
- number-word normalization
- pause-based line boundaries
- transcription error tolerance

Special parsing:

Examples:

- “one hundred” → `100`
- “dot csv” → `.csv`
- “then” → chain operator
- “new line” → newline

Example:

spoken:

> “Open serial port COM three baud rate eleven fifty two hundred then write command LED on”

Parsed:

```cleartext
open serial port COM3 baud rate 115200
then write command LED ON
```

Potential roadmap:

- speech tokenizer
- number normalization
- punctuation normalization
- voice ambiguity handling
- optional wake-word tooling

---

# Unified Semantic Parsing

All dialects normalize before parsing.

Pipeline:

```text
detect dialect
↓
normalize tokens
↓
semantic parser
↓
AST
↓
schema resolution
↓
runtime
```

Examples:

Short:

```text
linspace → create linear space
```

Dictated:

```text
one hundred → 100
dot csv → .csv
then → chain operator
```

This keeps the parser unified.

---

# Why This Matters

Benefits:

## Human flexibility

Users choose:

- detailed syntax
- shorthand
- speech

without changing runtime semantics.

## AI compatibility

AI systems can emit canonical Standard dialect.

## Accessibility

Voice workflows become first-class.

## Faster iteration

Short dialect improves note-taking and prototyping.

## Stable runtime model

One AST and runtime avoids ecosystem fragmentation.

---

# Risks / Open Questions

Questions to resolve:

- automatic dialect detection vs explicit mode
- collision handling between dialects
- formatter rules
- ambiguity in speech parsing
- error messaging
- editor support
- linting strategy

Potential concern:

Too many aliases may reduce predictability.

Mitigation:

- canonical Standard dialect remains source of truth
- formatters normalize to canonical output

---

# Proposed Roadmap

## v0.7

Core syntax stabilization

## v0.8

Short ClearText

## v0.9

Dictated ClearText

## v1.0

Multi-dialect semantic runtime release

Launch framing:

> **ClearText 1.0**
>
> Semantic executable pseudocode  
> via typing, shorthand, or speech.

---

# Strategic Positioning

This expands ClearText from:

> a readable language

toward:

> a semantic language interface between humans, AI, and executable systems

ClearText becomes capable of bridging:

- typed input
- shorthand
- speech
- semantic indexing
- runtime execution
- AI orchestration

while preserving one coherent execution model.

That aligns strongly with the long-term project vision.
# Note

This document is design exploration and not part of the public beta language contract.
For public beta commitments, use `docs/public-beta-standard-dialect.md`.
