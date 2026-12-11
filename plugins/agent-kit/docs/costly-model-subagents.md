# Helpers on the costliest model class

Read on demand from agent-kit's rules ("Helpers and models"), for any helper on a Fable / Mythos-class model.

- When writing such an agent file, give it a 1-hour prompt cache: a helper's prompt cache lives 5 minutes, and after a
  longer pause its whole context is reprocessed at write price. A new or edited agent file needs `/reload-plugins` in a
  running session.

  ```yaml
  experimental:
    cacheTtl: 1h
  ```

- Continue the same agent (`SendMessage`) while its cache is warm, whatever its context size. Warm reads are cheap; a
  fresh agent rereads the code and loses the reasoning.
- The brief tells the agent to end every phase of work by writing a handoff note to a file: decisions, ideas rejected
  with reasons, the open problem, the files to read next.
- Start a fresh agent from that note only when a resume would be cold (a pause longer than the cache lifetime, such as
  a usage-limit reset) or the context nears the window ceiling.
- The parent reads the agent's context size from its transcript
  (`~/.claude/projects/<project>/<session>/subagents/agent-<id>.jsonl`; last request: input + cache read + cache
  creation tokens). Near about 85% of the window it tells the agent to write the note now and stop. Not checked:
  whether the agent reads that message before its next long request.
- Such an agent never reads run logs or raw results: a cheap analyst returns conclusions of about 2k tokens at most,
  and only those go to it.
