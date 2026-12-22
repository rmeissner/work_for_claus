# Plan: Thor's Hammer and Shield Holder

Component: `models/thor-holder/` (new model)

PR strategy: stacked

---

## Overview

Holders to hang a kid's wooden toy hammer and shield on the railing of a high bed. Each holder clips over the railing from above, without screws. The axe and the sword follow later in their own epic, on the same clip.

Phases (stacked, one PR each):

1. Railing clip and a small test piece to check the fit.
2. Hammer holder.
3. Shield holder.
4. Decoration, once the printed holders work on the bed.
5. Remove this plan.

---

## Architecture Decision

One model folder, `models/thor-holder/`, with one `generate.py` based on `manifold3d` and the existing `tools/stlkit`. No Blender, no new dependency. In the webapp only the list of model names in a test changes.

- **One clip, many holders.** The clip is a 2D side profile (an upside-down U). Every holder adds its own arm to that profile and extrudes it along the railing. The axe and sword only need a new arm.
- **Printed lying on the side.** The profile lies flat on the bed, so the layers run along the load path and the arms can't split off between layers. It also needs no supports.
- **One holder per item**, so they can be placed anywhere along the railing.
- **The hammer holder is two mirrored halves.** In one piece, the second prong would hang in the air while printing. Each half has one prong and half of the clip; they are joined in the middle with pins and glue.
- **The shield holder has a stop below the hook.** The shield's weight sits in front of its handle, so on a plain hook it would swing around the handle. The stop touches the shield's back below the handle and keeps it upright.

### Alternatives Considered

- **Screws:** rejected by the user in favor of a clip that leaves no marks.
- **One long bar for all items:** larger than needed, and the axe and sword are not measured yet.
- **One-piece hammer holder:** needs supports under a whole prong.

---

## Tech Specs

All dimensions in mm. Y points away from the bed, Z = 0 is the top edge of the railing. The values below were tried in a rough script (no collisions with the toys or the railing); they are named constants in `generate.py`.

### Measurements from the user

| Item | Size |
| --- | --- |
| Railing | 20 thick, 80 high |
| Hammer handle | 25 diameter, 250 long |
| Hammer head | 140 wide, 65 deep, 65 high |
| Shield handle | 25 diameter, 80 long, horizontal |
| Gap between the back of the shield and its handle | 30 (without the shield's plate) |
| Shield plate | 20 at the thickest part |

### Railing clip

- Slot exactly 20 wide, so the clip sits tight on the railing; top 6 thick.
- Front plate 6 thick and 80 long (the full railing height), back leg 5 thick and 40 long.
- Test piece: the bare clip, 10 wide.
- Rounded for the child: the profile's convex corners with 2.4 radius and the edges along both side faces with a 1 chamfer at 45 degrees (no supports); the slot's inner corners stay sharp. The hammer and shield holders do the same.

### Hammer holder

```
 side view                      front view

      ______                      __________
  ┌──┐|head|                     |   head   |
  │  │|    |_                    |__________|
  │  ├┴────┴─┘ lip                 ██ || ██   prongs
  │  │      /                      ██ || ██
     │    /    brace               ██ || ██   braces
     │__/                             ||
        || handle                     ||      handle
```

- Two prongs, each 14 wide, with a 28 gap for the 25 handle (3 play). 56 wide in total.
- Under each prong, a solid diagonal brace runs from the front end down to the bottom of the plate (80 below the top edge), so the prong can't bend down. It is as wide as the prong, so the handle still hangs freely between the two braces and no supports are needed.
- The head rests on the prongs 40 below the railing's top edge, with 69 of depth for the 65 head.
- A 10 high lip at the front: the hammer is lifted over it to take it out.
- The handle hangs 22 in front of the plate, so it doesn't knock against the railing.

### Shield holder

```
 side view

  ┌──┐         |
  │  │         | shield
  │  │ (o) |   |        o = shield handle
  │  │\___/    |
     │_________|  <- stop
```

- Hook 50 wide (the handle is 80), 26.5 opening for the 25 handle.
- The hook's lip is 8 thick, in the 30 gap behind the shield, and ends 6 above the handle's center.
- The stop ends 1 before the shield's back, about 45 below the handle's center. The shield then leans about 1°.

### Files

| File | Phase |
| --- | --- |
| `test-clip.stl` | 1 |
| `hammer-holder.stl` (print plate: both halves and pins), `hammer-preview.stl` | 2 |
| `shield-holder.stl`, `shield-preview.stl` | 3 |

The previews show the holder on a piece of railing with a simple stand-in of the toy, in color. They are not for printing.

### Checks

Following the README, the model script has no unit tests. `generate.py` itself fails if:

- a print file is not printable (`assert_printable`) or needs supports (`assert_supported`),
- a holder overlaps the railing or the toy's stand-in.

`pytest` checks that the committed STLs match the script.

---

## Implementation Phases

Every phase adds its files to `project.json` and updates the description. Phases 2 and 3 only depend on phase 1, but run one after another because of the stacked strategy.

### Phase 1: Railing clip and test piece

- **Depends on:** the merged plan. **Parallel:** no.
- **Files:** `models/thor-holder/generate.py`, `project.json`, `test-clip.stl`, and the new slug in `webapp/src/models/buildModels.test.ts`.
- The clip profile, the railing stand-in and the test piece.
- The test piece can be printed right away, to check the slot on the real railing before printing the holders.

### Phase 2: Hammer holder

- **Depends on:** phase 1. **Parallel:** possible with phase 3, not used (stacked).
- **Files:** `generate.py`, `project.json`, `hammer-holder.stl`, `hammer-preview.stl`.
- The prong profile with its brace, the two halves with pin holes, the pins, the print plate and the preview.

### Phase 3: Shield holder

- **Depends on:** phase 1 (stacked on phase 2). **Parallel:** possible with phase 2, not used (stacked).
- **Files:** `generate.py`, `project.json`, `shield-holder.stl`, `shield-preview.stl`.
- The hook with the stop, and the preview.

### Phase 4: Decoration

- **Depends on:** phases 2 and 3, printed and tried on the bed by the user. This phase does not start before the user confirms that the design works. **Parallel:** no.
- **Files:** `generate.py`, `project.json` and the STLs of both holders.
- Decorate the holders to match the theme (for example runes or lightning). The motifs and where they go are agreed with the user at the start of the phase.
- The decoration changes neither the fit nor the strength, and the holders still print without supports.

### Phase 5: Remove the plan

- **Depends on:** phases 1 to 4. **Parallel:** no.
- Check that every phase is implemented, then delete this file.

---

## Open Questions and Assumptions

### Open questions

| # | Question | Needed before | Why it matters |
| --- | --- | --- | --- |
| 1 | Is the **back** of the shield flat 45 below the handle, where the stop touches it? | Phase 3 | If the back is curved there, the stop gets longer or shorter. |
| 2 | Which decoration, and where? | Phase 4 | See phase 4. |

### Assumptions to validate

| # | Assumption | Needed before | If it is wrong |
| --- | --- | --- | --- |
| 1 | The exactly 20 wide slot fits over the railing. Printed slots often come out slightly narrower. | Printing the holders of phases 2 and 3 (print the test piece from phase 1) | The slot width changes, one constant for all holders. |

### Validated by the user

- The top edge of the railing is free, with at least 6 of space between the railing and the mattress, down to 40 below the top edge.
- The gap between the back of the shield and its handle is 30.
- The shield's handle has 80 of free length between its ends, so the 50 wide hook has 15 on each side.

### Assumptions that need no validation

These are decisions for this plan. Comment if you disagree.

- The holders hang on the outside of the bed. The hammer holder sticks out about 81 from the railing, so it should not hang above the ladder or where someone sleeps or sits below.
- The holders carry the toys only. They are not meant to hold a child who pulls or climbs on them.
- Material: PLA, like the other models. The print settings are decided in phases 2 and 3.
