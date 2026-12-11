# Base rules

The reply rules and message forms (language, reply length, questions, first lines per message kind, phone push) are
agent-kit's `plugins/agent-kit/rules.md`; their values are agent-kit's `plugins/agent-kit/values.json`, changed under
`values` in the user's `.claude/agent-kit.json` (agent-kit's `README.md`). The Lead's own values are in
`plugins/dev-kit/base-rules.json`, changed in the optional file overrides.json in the folder `.claude/dev-kit` of the
user's home, merged over the base values.

## Lead

A Lead's phone push body never starts with its own «L: <project>:» name either, since the phone titles the push with
it.
