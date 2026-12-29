# Remote compaction 404 experiment

Candidate workaround for openai/codex issue 71467, based on cfbdbdcc4a. The installed desktop build and this public revision are different. The original HTTP request body was not captured.

Run from the fork root with Python 3 and Rust 2024 support:

    python3 experiments/71467/check.py

This isolated simulation extracts the retry branches from the source and substitutes minimal request, error and transport types. It tests control flow, not production serialization, actual checkpoint installation or backend behavior. It does not read session files. It depends on source formatting.

See [native regression results and baseline reproduction](VALIDATION.md) for the original failure, reruns and limitations.

Run these native tests from `codex-rs` with the CI thread stack size.

    export RUST_MIN_STACK=8388608

    cargo test --locked -p codex-core --lib missing_reasoning
    cargo test --locked -p codex-core --test all remote_compact_v2_retries_missing_reasoning_on_a_request_copy

The workaround omits one rejected reasoning summary from the retry. This may affect the generated summary. It does not change persistence settings, and intentionally does not handle multiple missing IDs or different error messages.
