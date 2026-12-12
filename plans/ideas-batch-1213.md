# IDEAS batch 2026-12-13

Status: started 2026-12-13 by the Lead (plugin backlog, «Plugin backlog» of dev-kit:project-lead).

Entries of IDEAS.md (read each in full there):
1. «agent-kit: the user's direct request counts as the yes in a rule talk too» - Verdict: owner said yes (2026-12-12, L: Zhratva). Build it as its What says.
2. «The owner's ask to pass something goes as ДОРУЧЕННЯ, never a mailbox letter» - the owner asked for it himself (2026-12-12, via L: Job). Build the mechanical hold its What names (mail send refuses or warns on a letter that carries the owner's words or his ask, pointing to SendMessage ДОРУЧЕННЯ), plus the one line in dev-kit:project-lead if needed.
3. «A project's own session kind picks its push level» - owner: «Поки відкладаємо як ідею». Only add its Verdict line (keep as an idea; owner: yes 2026-12-11).

Rule text edits go through rules-kit:edit-rules. Remove built entries from IDEAS.md in the same branch; bump plugin versions with release marks.

Success criterion: each entry's Cheapest test passes (1: a rule talk with «запиши X» gets no «Записати?»; 2: mail send refuses the owner's-ask text as a letter, a test covers it); tests and lint green.

## Progress (Manager)

- 1 built: agent-kit rules.md, «Check before you act or agree» and «Rule edits»: a direct request to make a named edit is the yes in a rule talk too. agent-kit 0.2.1.
- 2 built: `owner_ask()` in dev-kit scripts/message_kinds.py; `mail send` refuses it (exit 3), hooks/message-form.py refuses it by SendMessage, both pointing to ДОРУЧЕННЯ. messages.md «How it is sent» and docs/features/session-mailbox.md updated; tests in test_message_form.py and test_sessions.py. No dev-kit:project-lead line: the hold covers the Lead's send too. dev-kit 0.1.242.
- 3: Verdict line added.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD
