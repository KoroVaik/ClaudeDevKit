"""The fixed lists the store shares: the kinds of a problem, as `dev-kit-records problem --kind` takes them and as the
importer of live lines accepts them (a `problem` line of another kind is an import problem line, not a row)."""

PROBLEM_KINDS = (
    "reask", "mismatch", "redone", "dup_shared", "dup_reread", "dup_launch", "long_session", "opus_coder", "token_spend",
    "token_waste", "repeated_call", "failed_calls", "hook_refusal", "many_calls", "slow_call", "long_pause", "claude_app",
    "talk_check", "script_candidate", "rebuilt_artifact", "no_result", "packet", "agent_report", "weak_code", "spend_sign",
    "experiment_alarm", "cold_cache", "compaction", "api_error", "model_refusal", "tool_denied", "long_wait", "wake_failed",
    "move_failed", "unexplained_limit_rise", "task_redone", "task_cancelled", "owner_correction", "needless_message",
    "gap")
