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
