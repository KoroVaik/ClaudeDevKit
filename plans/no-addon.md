# dev-kit works with an add-on plugin's folder missing

Task «M: Основний плагін без додаткових», 2026-12-18. From [the backlog](../BACKLOG.md).

## Now

dev-kit is the base; the add-ons (rules-kit, spend-kit, web-kit, unity-kit, pc-kit) fill its slots
([the map](../docs/tech/map.md)). That dev-kit works without them was only read in the code; no test does it.

## Wanted

- A test that runs dev-kit's hooks and `bin` commands from a temporary copy of the plugins in which one add-on folder at
  a time, and then all of them, is missing: no crash, no refused tool call; a slot nobody fills is passed over or said in
  one line.
- What breaks is fixed, in dev-kit. An import or path from a base plugin to an add-on that the test finds is a defect.

The test never touches the real plugin folders, the registry, the store or the network.

## Success criterion

The test passes and takes no more than about a minute in the full run; put back one found defect (or break one slot
lookup on purpose) and it fails.

## Also

Remove the item from BACKLOG.md.

## Result

- `tools/tests/test_no_addon.py` (6 s alone): all hooks and `bin` commands of dev-kit from a whole copy, without each
  add-on and without all; the answers must equal those of the whole copy.
- One defect found and fixed: without web-kit the install check warned at every session start "plugin web-kit not found",
  since the «Design:» rules named `web-kit:designer`; they now name only the slot. Nothing else broke.
- Proven to fail: with that defect put back, and with four slot lookups broken on purpose (one at a time).
- Not covered: agent-kit's own hooks, and the plugin cache layout (`test_slot_plugin.py` covers its lookup).

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD
