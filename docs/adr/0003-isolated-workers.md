# ADR 0003: bounded workers and parent provider broker

Status: accepted for the development implementation, 2026-11-30.

The API executes input parsing in a child process. Native mode denies network and
restricts filesystem access using macOS sandbox-exec or Linux bubblewrap. Parent
monitoring bounds process-tree RSS and elapsed runtime, and kills the process group
on completion or failure. JSON frames replace executable object serialization.

Provider credentials remain in the parent. The parent validates fixed endpoints,
models, account budgets and free routing before attaching credentials. The worker
receives a placeholder only. Hosted access still requires explicit server policy.

A documented process-only mode supports lightweight serverless deployment; it is
weaker than native isolation and cannot enable legacy/media adapters. Native tests
on macOS passed. Linux and container verification remain separate release gates.
