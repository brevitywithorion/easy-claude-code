# Layer 5: State Management And Slash Commands

[中文](./l5-state-commands.md) | English

## Core Question

How does Claude Code organize and update conversation history, user settings, and command behavior?

## Run First

```bash
python examples/l5_state_commands.py
```

## Read First

- `state/`
- `commands/`
- `history.ts`
- `context.ts`

## Search Anchors

- `AppStateStore`
- `setState`
- `compact`
- `history`

## What To Notice

- which state needs immutable updates
- why slash commands look like a command registry instead of special syntax
- how history, UI state, and QueryEngine-local state are separated

## Demo vs Real Source

The demo keeps the store and command shape. The real implementation has many more fields, longer lifetimes, and stricter persistence/effect boundaries.

### Offline `/compact` Demo Behavior

In the offline example, `/compact` **does not call a model or preserve real conversation meaning**: it replaces `messages` with a single count-only placeholder message, `{"role": "system", "content": "[已压缩 N 条历史消息]"}`. If `/compact` is repeated with no new messages, the second command returns `历史已压缩为摘要`, keeps that placeholder message, and skips `store.set()`, so it does not add another undo entry.

Reproducible offline sequence:

```text
1. Add two ordinary messages (for example, two add_message(store, "user", ...) calls)
2. Run /compact        → returns "已将 2 条消息压缩为摘要"; history becomes 1 count-only placeholder and undo depth increases by 1
3. Run /compact again  → returns "历史已压缩为摘要"; keeps "[已压缩 2 条历史消息]" and undo depth is unchanged
```

### Offline Simulated Costs and `/clear`

The offline demo makes no real model requests and incurs no provider billing. Starting from `$0.0000`, each ordinary input adds a fixed simulated cost of `$0.0002`. `/cost` only displays the cumulative amount, and neither `/cost` nor `/clear` adds any cost. `/clear` removes the conversation messages but preserves the cumulative simulated amount.

A reproducible synthetic sequence, with one input per line:

```text
hi → /cost → /clear → /cost → again → /cost
```

| Step | Input | Result |
| --- | --- | --- |
| 1 | `hi` | Adds a simulated `$0.0002` |
| 2 | `/cost` | Displays `$0.0002` |
| 3 | `/clear` | Clears messages and keeps the cumulative amount |
| 4 | `/cost` | Displays `$0.0002` |
| 5 | `again` | Adds another simulated `$0.0002` |
| 6 | `/cost` | Displays `$0.0004` |

## Questions To Answer

1. Why should message history not simply live inside a global singleton?
2. Is `/compact` more like a tool, a UI event, or a state transition?
3. What kinds of state should persist across sessions, and what kinds should not?
