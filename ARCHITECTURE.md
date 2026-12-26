# Krikbuzz Live — Architecture

```text
React + Vite (mobile browser)
  | REST: auth, match, predictions, chat, ask
  | WebSocket: /ws?matchId=demo&since=lastSeq
  v
FastAPI
  | JWT auth + role checks
  | simulator task (3-second delivery loop)
  | REST routes + WebSocket hub
  v
SQLAlchemy persistence
  | users
  | balls (unique increasing seq per match in app logic)
  | predictions (unique user/match/innings/over)
  | chat_messages
  v
SQLite local / PostgreSQL production
```

## Data model
- `users`: unique email, password hash, role (`fan` or `admin`).
- `balls`: match, seq, innings, over, ball, batter, bowler, batter runs, total runs, wicket, legal-ball flag, commentary, timestamp.
- `predictions`: user, match, innings, over, bucket, points, scored; unique user/match/innings/over.
- `chat_messages`: match, user, display name, text, timestamp.

## Reconnect protocol
Client tracks the highest processed `seq`. On reconnect it connects with `since=<seq>`. The server registers the socket, queries persisted rows with `seq > since` in ascending order, sends replay, then the socket receives live broadcasts. The current demo is a single-process implementation; for strict no-gap guarantees under concurrent writes, use a per-match async lock around replay/live handoff and a durable event cursor. For multiple instances, publish committed balls through Redis pub/sub.

## Trade-offs and next steps
- SQLite minimizes local setup; PostgreSQL is required for production concurrency.
- The in-memory WebSocket hub is appropriate for a single demo instance, not horizontal scaling.
- Chat's starter moderation uses a conservative blocklist and must be replaced/augmented with semantic LLM moderation.
- Commentary template is generated only from ball fields; a background LLM worker can replace it without delaying ball persistence/broadcast.
- Ask-match uses SQL-backed deterministic aggregation rather than free-form LLM generation, preventing fabricated numeric answers.
