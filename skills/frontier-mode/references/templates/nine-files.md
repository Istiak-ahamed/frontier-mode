# Nine-file set templates

Copy each block into its own file at wrap-up. Fill only what you know. Leave a section out rather
than pad it.

## CLAUDE.md

```
# <Folder name>

<One line: what this folder is.>

| Question | File |
|---|---|
| What is it for? | PRD.md |
| How is it built? | Architecture.md |
| What must I not break? | Rules.md |
| What shipped, what is next? | Phases.md |
| Look and feel? | Design.md |
| Where are we now? | Memory.md |
| How do I resume? | handoff.md |
| How did we get here? | updates.md |

## Traps
- <the few things that bite people here>
```

## PRD.md

```
# PRD

## Purpose
## Users
## Success looks like
## Non-goals (with reasons)
- <non-goal>: <why>
```

## Architecture.md

```
# Architecture

## Shape
<folders and what lives where>

## Contracts
<interfaces between parts>

## Data
## Deploy
```

## Rules.md

```
# Rules

- <rule>. Why: <what went wrong without it>.
```

## Phases.md

```
# Phases

## Shipped
- Phase 1: <milestone>

## Next
- <milestone>
```

## Design.md

```
# Design

## Tokens
## Patterns
## Components
## Layout and responsive rules
```

## Memory.md

```
# Memory

## Current state
<One screen at most. Where things stand right now.>

## Progress log
- <date>: <one line>
```

## handoff.md

See `handoff.md` in this folder.

## updates.md

```
# Updates (newest first)

## <date> <time>
- Done: <what>
- Decided: <decision, by whom>
- Learned: <learning>
- Problem and fix: <problem>: <fix>
- Next: <next step>
```
