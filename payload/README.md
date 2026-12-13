> **Historical baseline documentation:** counts and feature descriptions below predate the slim rewrite. Refer to `SLIM_TRIAL_README.txt` and `payload/ORDER.txt` for this trial.

# The payload, split

`payload/parts/` is the source. `v6tmp/.../jni/include/cpp/srcpy.cpp` is
**generated** — do not edit it by hand any more.

```
payload/
  ORDER.txt          the load order (readable, reviewable, one part per line)
  PARTS.md           every part: lines, bytes, the functions it defines
  parts/
    boot/            2 parts   stage telemetry
    core/           12 parts   logging, UDP, proto, name translation, hook table,
                               game-thread pump, feed supervisor, DLC context
    weapon/         15 parts   gun skins, cases, tracer/muzzle/kill FX, showroom
    melee/           7 parts   catalog, vault, equip
    unlock/          5 parts   unlock panel, executions, lobby hero, IHallItems
    striker/         5 parts   suit, per-scene buttons, DSID, arm skin, cinematics
    scope/           3 parts   optic/scope sync (~446 KB, the biggest area)
    diag/            5 parts   evidence dumps, emote inventory, autodebug
    aim/             1 part    aimbot, 108 lines, closed since v61
```

So to work on scopes you open `payload/parts/scope/scope_sync.py`. To work on
weapon FX, `payload/parts/weapon/weapon_tracer.py`. `ORDER.txt` decides what
loads when; the directory name is just where the code belongs.

## Why it is split this way

The payload is one Python module, 2,620,790 bytes in 63,507 lines, embedded in
the APK's kernel `.so` as a single C string. It was one file. That made every
edit a scroll through 63,000 lines and made it easy to miss that a function was
defined twice.

It is now 55 files. They are **contiguous byte slices of that one module**,
concatenated in filename order. They are not imported, not modules, not
namespaced. Same bytes in, same behaviour out — the assembler asserts that.

I did *not* turn them into real modules, and that was deliberate:

- **Every fragment reaches into globals owned by other fragments.** The hook
  table, the UDP sockets, the config dict, `_plog`. Turning those into imports
  is a rewrite of 60,000 lines, and a rewrite of the payload is not a change I
  can verify for you by reading a diff.
- **The payload slot has 6,663 bytes of headroom.** An `import` rewrite would
  change line counts, function bodies and byte counts at once, and the only way
  to find out if it fits is to build and flash — with no way to tell a slot
  overflow apart from a logic bug in the rewrite.
- **A slice split is provably a no-op.** The pieces concatenate back to
  `sha256 6b84c33d…`, byte for byte. If the assembled payload hash changes, the
  split broke something, and `tools/harness/r81_split.py` says so.

So: real modules would be nicer, and they are not worth the risk while the
budget is this tight. The split buys the thing you actually asked for — you can
open `payload/parts/p47_scope_sync.py` and work on scopes without loading the
other 58,000 lines.

## Workflow

```sh
tools/dev.sh            # assemble, verify, run every harness (7 suites)
tools/dev.sh --quick    # assemble + verify only
tools/trim_payload.py   # reclaim slot bytes (whitespace only, AST-checked)
```

Editing by hand is fine — open the part, change it, run `tools/dev.sh`. The
assembler rebuilds `srcpy.cpp` from the parts, so the file that gets embedded is
always the file you edited. If you edit `srcpy.cpp` directly, `dev.sh` will
notice the mismatch and overwrite it, which is the point.

To check without writing anything:

```sh
python3 tools/assemble_payload.py --check
```

## The layout

Phases, roughly in load order — see `PARTS.md` for the exact table of every part
with its line count and the functions it defines.

| phase | parts | what |
|---|---|---|
| boot | 2 | stage telemetry, module preamble |
| core | 12 | logging, UDP, proto helpers, name translation, the hook table, the game-thread pump, feed supervisor, DLC context |
| weapon | 17 | gun skins, cases, tracer/muzzle/kill FX, showroom, loadout icons, killcast |
| melee | 5 | melee catalog, vault, equip |
| unlock | 6 | unlock panel, executions, lobby hero skins, IHallItems |
| striker | 6 | striker suit, per-scene buttons, DSID layer, arm skin, TPS-emote channel, cinematics dolls |
| scope | 3 | optic/scope sync — the biggest single area, ~446 KB |
| diag | 5 | one-shot evidence dumps, emote inventory, autodebug |
| aim | 1 | aimbot, 108 lines, closed since v61 — leave it alone |

## Two rules

1. **Never reorder, rename or delete a part without editing `ORDER.txt`.**
   The order is explicit data, not filename order. `r81_split.py` fails if a
   part exists on disk but is missing from `ORDER.txt`, because that would
   silently drop code out of the build.
2. **Never move code between parts without bumping the payload stamp.** The
   stamp is what makes a device log traceable to a build.

## About `tools/trim_payload.py`

The payload slot is a hard 2,627,453-byte budget in the kernel `.so`. When a fix
does not fit, the trimmer removes **whitespace only** — separator-only comment
lines, runs of 2+ blank lines, trailing spaces. It never removes a comment with
words in it and never touches code, and it is string-literal aware (a blank line
inside a docstring is content). The guarantee is machine-checked:
`ast.dump(include_attributes=False)` must be identical before and after, so every
constant, name and statement is unchanged and only line numbers move.

## Known debt, found by the split

36 top-level names are defined more than once — `_get_forced_weapon_skin` nine
times, `_plog` twice, `_game_pump` three times. Python silently keeps the last
definition, so the earlier ones are dead code. This is very likely one reason
fixes have "installed but not run" in the past: patching the first definition of
a name does nothing.

`tools/harness/r81_split.py` prints the full list every run. It does not fail on
it yet, because fixing it is a behaviour change and I am not making one of those
unseen. When the slot gets trimmed, this is the first thing to clean up.
