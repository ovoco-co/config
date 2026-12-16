# ADR 0002: No message broker in the kit; an outbox table if another system wants its events

Status: accepted, 2026-12-15. The architect decided it, after the owner asked about RabbitMQ.
It draws on two of the program's reports, *RabbitMQ Book Findings* and *Removing The SQLite
Step* (both 2026-11-28, in the CM reports folder), and builds on ADR 0001.

## Context

RabbitMQ is being evaluated on Bravo for two of the program's own systems. That raises two
separate questions, and this record answers both:

1. **Should the kit use a broker** for its own work?
2. **If other systems on Bravo want the kit's events**, such as gate results, approvals and
   receipts, how do they get them?

A third point isn't a question about the kit's design, but it's recorded here so it isn't
lost: **RabbitMQ on Bravo is software the program runs**, so it's a configuration item like
any other.

What the books agree on (nine books, read against six questions in the report):

| When messaging pays | The kit |
| --- | --- |
| Consumers go offline, and work must wait for them | No: the kit's steps run to completion |
| Bursts would overload the target | No: its volume is set by people and the clock |
| Several systems read the same events | Not today. Possibly on Bravo later |
| An answer is needed at once | The gate needs one at once. The books say: use a direct call |

"An application is only as resilient as its weakest microservice or infrastructure component"
(*Practical Microservices*, ch. 6). A gate that waited on a broker would fail whenever the
broker did.

## Decision

1. **The kit takes no broker connection.** Its commands and the gate stay direct, as they are.
2. **If another system asks for the kit's events, the kit writes them to an outbox table** in
   the CM database, `records.outbox`, in the **same transaction** as the record the event is
   about. That's the transactional outbox pattern (*Ultimate Microservices with RabbitMQ*,
   ch. 5).
3. **A small bridge, outside the kit, publishes the outbox** to the broker, and marks each row
   sent once the broker confirms it.
4. **RabbitMQ and Erlang on Bravo are managed as configuration items**, with a baseline, and
   their topology is modeled in the CMDB.

Points 2 and 3 are built **only when a system on Bravo asks for the feed**. Until then, this
record keeps the design ready, and nothing is added to the kit.

## How it works, in pictures

### The kit today: direct, with no broker

```mermaid
flowchart LR
    person["A person, or a scheduled job"] -->|"runs a cm command"| kit["cm-kit"]
    kit -->|"saves the record"| sql[("SQL Server<br/>the CM database")]
    build["A build"] -->|"runs the gate, waits for the answer"| gate["the gate"]
```

Nothing waits on anything but SQL Server. That stays true whatever is decided about a feed.

### If Bravo asks for the kit's events

```mermaid
flowchart LR
    kit["cm-kit"] -->|"one transaction:<br/>the record AND its event"| sql[("SQL Server")]
    bridge["The bridge<br/>(outside the kit)"] -->|"1. reads rows not yet sent"| sql
    bridge -->|"2. publishes each one"| mq["RabbitMQ"]
    mq -->|"3. confirms it's stored"| bridge
    bridge -->|"4. marks the row sent"| sql
    mq --> a["System A"]
    mq --> b["System B"]
```

**Read it like this:** the kit only ever talks to SQL Server. The record and its event are
saved together or not at all, so an event can never describe a decision that wasn't saved,
and a saved decision can never lose its event. The bridge is the only thing that talks to
RabbitMQ.

### What happens when RabbitMQ is down

```mermaid
sequenceDiagram
    autonumber
    participant K as cm-kit
    participant D as SQL Server
    participant B as The bridge
    participant R as RabbitMQ
    K->>D: Save the approval and its event (one transaction)
    Note over K: The command finishes. It never waited on RabbitMQ
    B->>D: Any rows not sent?
    D-->>B: The approval's event
    B-xR: Publish (RabbitMQ is down)
    Note over B: The row stays "not sent". The bridge tries again later
    B->>R: Publish (RabbitMQ is back)
    R-->>B: Confirmed
    B->>D: Mark the row sent
```

An outage **delays** events. It doesn't lose them, and it doesn't stop the kit.

## The outbox table, when it's built

| Column | What |
| --- | --- |
| `id` | the row's number, in the order the events happened |
| `event_id` | a stable unique ID, so a consumer that sees an event twice keeps one |
| `type` | what happened, such as `acceptance.approved` or `gate.result`; it's also the routing key |
| `content_type` | the event's format and version, such as `application/vnd.cm-kit.acceptance.v1+json` |
| `body` | the event, as JSON, with a published JSON Schema for each type and version |
| `occurred_at` | when it happened, UTC |
| `sent_at` | when the broker confirmed it; empty until then |

It's added by a numbered migration, like every records table. The code that saves a record
adds its event through the records session, before `commit()`.

## The feed's rules (from the books)

| Rule | Why |
| --- | --- |
| Durable exchange and queues, and persistent messages: all three | A restart loses a message missing any one |
| Publisher confirms; mark a row sent only after its confirm | The bridge knows the broker has it |
| One topic exchange of events, routed by `type` | A new consumer binds its own queue with no change to the bridge |
| At-least-once delivery, so consumers drop repeats by `event_id` | Retries and crashes deliver some events twice |
| Versioned `content_type`; add a field first, remove the old one a release later | Consumers aren't surprised, and refuse a version they don't know |
| Core features over plugins (dead-letter with TTL, not the delayed-message plugin) | Each plugin is one more thing to bring to Bravo and approve |

The bridge uses Pika, in its blocking mode: one pure-Python wheel, BSD-3-Clause, no required
dependencies. In Kubernetes it's the cluster's one always-running piece, a small Deployment
with one replica (see `phase-11-kubernetes.md`).

## RabbitMQ as a configuration item on Bravo

This is worth doing whether or not a feed is ever built.

| Part | How a baseline takes it |
| --- | --- |
| `rabbitmq.conf` | the file, as it is; a change needs a restart and a change request |
| Environment variables (node name, ports, `RABBITMQ_BASE`) | a recorded list for each node |
| Definitions: users, virtual hosts, permissions, exchanges, queues, bindings, policies | `rabbitmqadmin export`, kept as sensitive (it holds password hashes) |
| Enabled plugins | the list, with each `.ez` file |
| Erlang | its version, beside RabbitMQ's, as a matched pair |
| The Erlang cookie | a secret: in the vault, never in the baseline's text |

```mermaid
flowchart LR
    export["Definitions export<br/>from the broker"] --> cmdb[("The CMDB")]
    cmdb --> ex["Exchanges"]
    cmdb --> q["Queues<br/>(node, classic or quorum)"]
    cmdb --> bind["Bindings<br/>(routing keys)"]
    svc["Services that publish<br/>or consume"] -->|"Resource Interface records"| bind
    bind -->|"a change here touches<br/>every service bound to it"| impact["Change impact<br/>named before approval"]
```

The next steps, for the CM lead to take up when the evaluation is ready:

1. Read the versions of RabbitMQ and Erlang on Bravo.
2. Record both as software items with their install, and take a first baseline.
3. Model the topology from the definitions export.
4. Build the outbox and the bridge only if a Bravo system asks for the feed.

## Consequences

- **Good:** the kit keeps one dependency for its records, SQL Server, and the gate keeps its
  direct answer. A feed, if one comes, can't lose or invent events, because it shares the
  records' transaction.
- **Cost:** a feed means one more running piece, the bridge, with its own deployment and
  monitoring. That's the right place for the cost: outside the kit, and only when there's a
  consumer.
- **Rejected:** the kit publishing to RabbitMQ directly (the kit would fail when the broker
  did, and a crash between saving and publishing would lose or invent an event); the kit's
  JSON files as the outbox (the earlier report's idea: the record and the event aren't saved
  together, so the bridge must guess what changed).

## Sources

- *RabbitMQ Book Findings*, 2026-11-28: the nine books, with chapter and line for each finding.
- *Removing The SQLite Step*, 2026-11-28: the outbox idea, and the move-or-point table that
  Phase 9 now follows.
- ADR 0001, and `phase-9-system-of-record.md` for the records session.
