# Remote compaction regression test for openai/codex#71467

The test exercises the native Rust client with a local mock Responses endpoint. It triggers manual V2 compaction, supplies one missing-item 404, then checks the retry input and the next turn. No user history or service credentials are required.

## Reproduce

Use macOS arm64, Rust 1.99.1 and the fork at `660731bb5cfc7d817d15076d293f6c8bd2f7d94a`. From the repository root, use a disposable worktree to keep the test identical on both runs.

```sh
git worktree add --detach ../compact-check 660731bb5cfc7d817d15076d293f6c8bd2f7d94a
cd ../compact-check/codex-rs
export RUST_MIN_STACK=8388608 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=5
case_name=remote_compact_v2_retries_missing_reasoning_on_a_request_copy
git restore --source=cfbdbdcc4a6308425c91e70d30fca332f1bdd530 -- core/src/compact_remote_v2_attempt.rs
cargo test --locked -p codex-core --test all "$case_name" -- --nocapture
# The baseline should fail at the request-count assertion.
git restore --source=HEAD -- core/src/compact_remote_v2_attempt.rs
cargo test --locked -p codex-core --test all "$case_name" -- --nocapture
cargo test --locked -p codex-core --lib missing_reasoning -- --nocapture
cargo test --locked -p codex-core --test all 'suite::compact_remote::' -- --nocapture --test-threads=1
cargo test --locked -p codex-core --test all 'suite::compact_remote::' -- --nocapture --test-threads=2
```

Check the output for network-related skips. The test needs loopback access. For the recorded runs, Cargo used a local checkout of the pinned V8 revision `90a65f887a0c0f048f3784afbcb320b373c8a2e0` to avoid a stalled submodule download. Only the V8 source entry differed in the lockfile. The CI stack size above resolved a default-stack overflow.

## Recorded results

| Check | Result |
|---|---|
| Original implementation with regression test | Failed with 3 requests, expected 4 |
| Patched implementation | Passed with 4 requests. Only the rejected reasoning item was omitted. One compaction trigger remained and the next turn used the returned checkpoint. |
| Missing-item matcher | 1/1 passed |
| Remote compaction module, first two-thread run | 41/43 passed. Two GCP cases saw one request, expected three. |
| GCP cases alone | 2/2 passed |
| Module reruns | 43/43 serial and 43/43 with two threads |

The initial GCP failures remain unexplained. The counts overlap. This experiment does not establish why the production service lost the reference or whether the affected desktop build recovers.
