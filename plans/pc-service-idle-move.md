# PC Service's idle move

Owner's words (2026-12-13, «так» to the Lead's proposal): «Запустити нову сесію «M: Самоочищення PC Service»? (PC Service сам очищатиме свою розмову, коли простоює, як інші сесії)».

Links: BACKLOG.md item «PC Service's idle move»; [Catch wasted work](../docs/features/catch-wasted-work.md); the earlier check (result 2026-12-11: `/clear` then the handoff load line, typed in the Remote Control server session, keep the phone entry and clear the context; the watcher's `--bg --resume` move cannot do it).

Problem: the watcher has no way to type `/clear` into the PC Service server session, so PC Service never gets the idle move other sessions get.

Success criterion: when PC Service sits idle past the idle-move point, its context gets cleared and it continues from a handoff, with the same phone entry («RosPC korov») kept and no action by the owner; checked on one real or replayed move (state what was checked live and what was not).
Fallback if no way to type into the session is found: PC Service asks the owner once to type the two lines, and that is stated in the docs.

## Spend

Spend: ~3.5% of the weekly limit, estimate (2026-12-14/15 try ~1.2%); API: 0 USD

## Findings (2026-12-13, Manager)

- PC Service's process is `claude --print --sdk-url ... --input-format stream-json`, child of `claude remote-control`: its input comes only from the cloud session (the phone path), so the watcher cannot type into it locally.
- Every Remote Control server session has the tool `mcp__claude-code-remote__send_later` (seen in the tool list of PC Service and of the 2026-12-11 throwaway server): "Schedule a message to be delivered back into THIS SESSION at a future time", one-minute steps, waits for a running turn to end. It goes in by the same cloud path as a phone message.
- Plan: the watcher asks PC Service to move like other sessions (its own move line); PC Service saves a handoff, then calls `send_later` twice: `/clear` in 1 min and `/continue-work-in-another-context load <file>` in 2 min, and ends its turn.
- Unknown (needs one live run): whether a `send_later` message `/clear` runs as a command. Never used before (no tool call in any transcript).

## Result (2026-12-13)

- Built: the watcher asks PC Service to move ($ServiceMoveLine, same gates as a lead; its size baseline dropped 300 s after the ask); hub.md "Idle move" tells it to save a handoff and schedule `/clear` + the load line by `send_later`. Feature doc and BACKLOG updated; pc-kit 0.1.76.
- Checked: full test suite passes (new test for the PC Service ask); the tool schema has `delay_minutes`.
- Not checked live: the live probe on PC Service was not done - its old rules made it ask the owner first (in its own chat). The Lead chose to release and check the first real move (BACKLOG item).

## Live test failed (2026-12-13, ДОРУЧЕННЯ from PC Service, owner «Ок.»)

PC Service did hub.md "Idle move": `continue-work-in-another-context save`
(C:/Users/korov/.claude/handoffs/korov/pc-service-idle-move-test.md), then `send_later` "/clear" (1 min) and
"/continue-work-in-another-context load pc-service-idle-move-test.md" (2 min). Both arrived at 12:20 and 12:21 as plain
messages from the routine (trigger), not as commands: the context was NOT cleared and the load skill did not run. So
the `send_later` route does not work for `/clear`; the "Idle move" rule must change.

Task (Lead, 2026-12-13): find a route that really clears PC Service's context and keeps the phone entry «RosPC korov»
(the 2026-12-11 result: `/clear` typed in the session works; the watcher's `--bg --resume` move does not). If none is
found, stop PC Service's idle move (a stopgap, named so) and record the fact in claude-facts through the facts-keeper.
Also: this ДОРУЧЕННЯ is the first real relay from PC Service to a Lead (BACKLOG «Check a real relay from PC Service to
a Lead»): it arrived and the Lead acted on it.

## Route search (2026-12-13, Manager)

- Phone-typed `/clear` runs as a command (2026-12-11); `send_later` text comes as a routine trigger, not a command (live test above).
- The only other route seen: post the user event through the cloud API as the phone does (Claude Code's `sendEventToRemoteSession`, `POST .../events`). Its code says a session bound to this machine refuses an unsigned event and the sender "resends signed". Making the watcher sign and post owner-like messages means working around that guard; not tried.
- No local way: the session's input is only the cloud stream (Findings above).

## Part 2: the bad talk with PC Service (Lead's ВКАЗІВКА, 2026-12-13)

Owner via PC Service: «Передай всю інформацію DevKit-ліду стосовно всіх проблем цих. Також передай, що спілкування з цією сесією, з тобою, тобто, дуже погане. Нехай проаналізує цю сесію і попередньо те, що очистилось до цього.»
Facts from PC Service:
1. Idle move ~18:09: the handoff (~/.claude/handoffs/korov/pc-service-idle-move-test.md) put the open problem (session «Factorio сервер з'єднання») only under «Later facts» and wrote «No task in progress» in Goal; after the load the talk was not continued. Owner: «Не розумію, чому ти не підхопив нашу розмову і не продовжуєш її.»
2. «Factorio сервер з'єднання» (MyPC) not reachable from Claude on the phone: the Claude desktop app waits for a Remote Control re-sign-in since 14:01 (remoteControlAwaitsSignIn in its local session file, checked 18:10).
3. The send_later /clear failure (above).
4. The owner was angry at repeated and one-word replies before the move.
Transcripts: before 7966c247-5da3-505e-9f88-279448e31671.jsonl, after a7e62dc5-2b91-49f9-bb57-e44c9935bc73.jsonl (~/.claude/projects/C--Users-korov/).
Task: find the rule lines behind each problem; fix them through rules-kit:edit-rules; say whether the owner must sign in again by hand.

### Part 2 result (2026-12-13, Manager)

- Repeat (17:08): after «просто ти пояснив якось невірно» it explained again. Against agent-kit rules.md "After a correction" and "Never re-send": model behaviour, no rule change.
- One-word replies «Зрозумів.», «Ок.» (17:08): came right after the word-caps hook hint «не повторюй її ... тримай у лімітах» (cause likely, not replayed). Fix: the hint now says to still answer by meaning, never one word (agent-kit 0.2.9 values.json; the owner's override in ~/.claude/agent-kit.json).
- Lost topic: the handoff was patched by one Edit, the Factorio problem left as a later fact, Goal «No task in progress», Next step «nothing else». Fix: continue-work-in-another-context SKILL.md step 2: an open problem the user still talks about is main work, goes in the goal, and the next step continues it; editing an earlier handoff redoes the sort (global skill, ~/.claude, not in git).
- «Нахріна ти вийшов із застосунку»: PC Service did not sign out; its ask to sign in read as if it had. Model wording, no rule change.
- Sign-in: only the Factorio session has remoteControlAwaitsSignIn (since 14:01), and remote-control-state.json has authStaleNotified. Not checked: whether signing in by hand clears it; no record of a try.
- Not changed: prompt mode of the handoff skill has no sort step; a "continue the talk" next step still needs the user's approval mark to start without asking.

## New try (2026-12-14, Lead)

Owner «так» (2026-12-14) to: «Запустити нову сесію «M: Кастомний компакт PC Service»? (PC Service знову сам стискатиме довгу розмову, щоб вона не обривалася, і не втрачатиме зв'язку з телефоном)». The send_later /clear arrived as plain text, so the idle move is off as a stopgap. Find another way that keeps the phone entry (BACKLOG top item); the success criterion and the fallback above still hold.

## Route search 2 (2026-12-14, Manager)

- Typed input: still none. A phone-like event needs the client event signer (Claude Code 2.1.346 strings: "Refused unsigned by a session bound to this machine; resending signed", `clientEventSigner`); forging it means working around a safety guard - not done, needs the Lead's yes and is not recommended.
- Found: Claude Code has a built-in idle compaction (settings `idleCompaction`, "turn off with \"idleCompaction\": false in settings.json"; env `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`, `CLAUDE_CODE_IDLE_THRESHOLD_MINUTES`, `CLAUDE_CODE_IDLE_TOKEN_THRESHOLD`; events `tengu_idle_compact_fired`, reasons `idle_compaction_off`, `not_one_hour`). It compacts a conversation after its prompt cache expired, inside the same session, so no input is typed and the phone link stays. Strings only; exact conditions not read (minified code).
- The owner's `~/.claude/settings.json` sets `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=500000` (origin: no record in this repo). No transcript under `~/.claude/projects` has a compact other than manual, auto or refusal, so it never fired (PC Service transcripts: no compact at all).
- Proposed route: let PC Service use the built-in idle compaction (a lower min-token gate for the PC Service server only, e.g. by env in `start-servers.ps1`, if a process env is not overridden by settings env - to check), plus a live check on one idle period. It is the built-in compact, not the custom handoff: the summary is Claude Code's own. Waits for the Lead's yes.

### Live test of the built-in idle compaction (2026-12-14, Manager; Lead's yes "built-in, PC Service only")

- `--settings <file>` with `env` wins over the user settings' env in a `claude --bg` session (the session's Bash printed `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=1000`, user value 500000). The PC Service server's child gets no `--settings` (its command line read), so reaching it this way is not shown.
- Test 1 (haiku, `--bg`, no Remote Control, min tokens 1000, threshold 2 min): no compact after 2 h 24 min idle, nor on a new message after it (a resumed copy; `compact_boundary` count 0).
- Test 2 (same plus `idleCompaction: true`, `precomputeCompactionEnabled: true`, `precomputeArmTokens: 1000`): no compact after 75 min idle.
- Verdict: the built-in idle compaction does not fire in a CLI session here; its strings name a host verdict (`no_host_verdict`) and a host that sends `/compact`, so it is likely driven by a host app (not checked). Route dropped. Test sessions stopped and removed.
- Left: the fallback of the success criterion (PC Service asks the owner to type the two lines). Waits for the Lead.

## Owner's approval (2026-12-15, «Discuss: Стискання розмови PC Service»)

Owner's words: to the fallback «Хай PC Service після простою пише тобі рядок, як почати чисту розмову?» - «я не хочу щоб мені треба було думати про те, як воно там чиститься, все має бути автоматично»; then «Так» to «Хай PC Service сам скорочує розмову, коли вона стає задовгою? (тобі нічого робити не треба)».

Agreed:
1. No owner action at all. The manual fallback (PC Service writes a line, the owner types `/clear` and the load line) is dropped; nothing of it is built.
2. PC Service is kept short by Claude Code's built-in auto compact (the one that runs when a conversation passes its compact window), not by the custom handoff compact and not by the idle compaction (that one never fired, «Live test» above). The summary is Claude Code's own; the phone entry «RosPC korov» stays, since the compact runs inside the same process and nothing is typed.
3. How: `start-servers.ps1` sets the env `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` for the PC Service (hub) server process only (`$p.Hub`), e.g. in the `powershell -Command` string before `claude remote-control` (`$env:CLAUDE_CODE_AUTO_COMPACT_WINDOW='100000'; claude remote-control ...`). Leads and other servers keep their window. 100000 is the talk's pick (the custom compact moves at 50k growth; PC Service talks are short); a builder may change it with a stated reason.
4. PC Service's idle move is removed, not kept as a stopgap: delete the Watcher's PC Service move branch in `plugins/pc-kit/scripts/watch-servers.ps1` (`$ServiceMoveLine`, its use, the `$ServiceMoveOn` switch and the move state it alone uses, such as `MoveAsked` and `ServiceBaseDropAt` for PC Service) and its test; rewrite `plugins/pc-kit/rules/hub.md` "Idle move" to one short rule: PC Service is never moved; Claude Code's auto compact keeps it short. Any doc line calling it a stopgap is brought in line.
5. Docs: `docs/features/catch-wasted-work.md` «Moving by a custom compact» states that PC Service is kept short by the built-in auto compact with the lower window, why (no way to type `/clear` into it; the idle compaction does not fire in a CLI session), and its accepted rule line; BACKLOG item «PC Service's idle move» closed. Facts for `plugins/dev-kit/claude-facts.md` through `dev-kit:facts-keeper` (checked facts below).
6. Done when: the hub's `$cmd` in `start-servers.ps1` sets the env and no other server's does; after a server restart, the PC Service child process (`claude.exe --print --sdk-url`, child of the `remote-control --name "PC Service"` process) has `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`, read with the script below (run `powershell -File <copy>.ps1 <pid>`; it prints the variable names; print values too for this check); the full test suite passes. The first real compact of PC Service is watched in its transcript (`compact_boundary` with `"trigger":"auto"`) as a post-release note, not a build gate.

Process env reader used in the talk (not in the repo; the builder copies it to a temp file):

```powershell
param([int]$ProcId)
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class PEnv {
  [DllImport("ntdll.dll")] static extern int NtQueryInformationProcess(IntPtr h, int c, byte[] b, int l, out int r);
  [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(int a, bool i, int p);
  [DllImport("kernel32.dll")] static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, IntPtr s, out IntPtr r);
  static IntPtr RP(IntPtr h, long a){ var b=new byte[8]; IntPtr r; ReadProcessMemory(h,(IntPtr)a,b,(IntPtr)8,out r); return (IntPtr)BitConverter.ToInt64(b,0); }
  public static string Get(int pid){
    IntPtr h=OpenProcess(0x0410,false,pid); var pbi=new byte[48]; int rl;
    NtQueryInformationProcess(h,0,pbi,48,out rl);
    long peb=BitConverter.ToInt64(pbi,8);
    IntPtr pp=RP(h,peb+0x20);
    IntPtr env=RP(h,(long)pp+0x80);
    var sz=new byte[8]; IntPtr r; ReadProcessMemory(h,(IntPtr)((long)pp+0x3F0),sz,(IntPtr)8,out r);
    long n=BitConverter.ToInt64(sz,0); if(n<=0||n>1000000) n=65536;
    var buf=new byte[n]; ReadProcessMemory(h,env,buf,(IntPtr)n,out r);
    return Encoding.Unicode.GetString(buf);
  }
}
"@
([PEnv]::Get($ProcId)) -split "`0" | Where-Object { $_ -ne '' } | ForEach-Object { ($_ -split '=',2)[0] } | Sort-Object
```

Checked in this talk (2026-12-14/15):
- `CLAUDE_CODE_AUTO_COMPACT_WINDOW=40000` in a throwaway `claude -p --model haiku` session (Claude Code at the owner's install) made the auto compact fire twice by itself in one turn (`compact_boundary` ×2, `"trigger":"auto"`, preTokens 152141 and 78228), although the owner's `~/.claude/settings.json` sets `modelSettings.<model>.autoCompactWindow: 1000000` for every model: the env wins over that setting.
- The PC Service child (`claude --print --sdk-url ...`, pid 17804) inherits its `claude remote-control` server's (pid 19900) environment: every parent variable is in the child except three session ids (`CLAUDE_CODE_BRIDGE_SESSION_ID`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_SESSION_ID`). Read with a PEB reader script (NtQueryInformationProcess + ReadProcessMemory, ProcessParameters+0x80 / +0x3F0); the script is in point 6.
- `~/.claude/settings.json` env has no `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (only `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`), so the process env is not overridden.
- Not checked: an auto compact in a `--sdk-url` (Remote Control) session itself; the test was `claude -p`. Same print-mode engine; watched on the first real compact (point 6).

Builder: «M: Кастомний компакт PC Service».

## Build result (2026-12-15, Manager)

- Built (pc-kit 0.1.83): `start-servers.ps1` prefixes only the hub server's command with `$env:CLAUDE_CODE_AUTO_COMPACT_WINDOW='100000'` (`$HubCompactWindow`); the Watcher's PC Service move is removed (`$ServiceMoveLine`, `$ServiceMoveOn`, `$ServiceBaseDropSec`, `ServiceBaseDropAt`; an old wake-state file still loads); hub.md "Idle move" is one rule; feature doc, BACKLOG and claude-facts (facts-keeper) updated. Rule reviewer: two stale lines, fixed.
- Checked: new tests (hub-only env line; idle PC Service gets no move ask), the full suite, lint.
- Not checked: the env in the live PC Service process - needs a server restart (the Lead does it after the merge).
- Check after the restart (one command, read-only): `powershell -ExecutionPolicy Bypass -File tools/proc-env.ps1` from the repo root. Pass: it prints `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000` under the PC Service session's pid. Before the restart it printed only the pid (read 2026-12-15, pid 17804).
- Post-release: the first real auto compact of PC Service (BACKLOG item).
