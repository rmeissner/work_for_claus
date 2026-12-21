# Plan: Koi Lamp

Component: `models/koi-lamp/`; it uses the shared fittings in
`tools/stlkit/lamps.py` without changing them.

PR strategy: stacked

Execution mode: web; the assistant creates PRs, and only the user merges.

---

## Overview

A third kids' table lamp stand, after the penguin and Roxi lamps. It is
a koi carp windsock in the style of a traditional Japanese koinobori
flag. The design is our own, after the user's reference photo.

- The koi stands upright on its open round mouth.
- Its body rises as a round tube.
- The tail is left out: the tube ends under the lampshade, which sits on
  top on the same "Loopy Lamp" MH001 connector as the other lamps. The
  koi looks as if it swims on up behind the shade.

Print and finish:

- The stand prints in two colors: a pink body and white eyes.
- The scales, the gill line and the mouth markings are stamped in
  (debossed), so they can be colored with a pen.
- The two side (pectoral) fins are part of the body.
- The two eyes are the only separate parts. They clip in with a pin and
  are glued.

Steps (stacked PRs):

1. Model the koi body: the hollow tube, the mouth that it stands on, the
   fins and the lamp connection.
2. Stamp in the scales, the gill line, the mouth markings and the fin rays,
   and add the eye pockets.
3. Add the eyes, the colored previews with the connector and the shade,
   and the print plate.
4. Replace part of the scales with stamped Japanese motifs (Osaka Castle, a pagoda,
   a torii gate, Tokyo Tower) and sakura blossoms.
5. Remove this plan.

---

## Architecture Decision

The model is a new `models/koi-lamp/generate.py` built with `manifold3d`,
like the Roxi lamp.

- **Shared fittings:** the koi uses the fittings in `stlkit.lamps`
  unchanged. These are the D peg holes, the printed pegs, the cable channel
  profile, the cable groove, the connector stand-in, the stability check,
  the material estimate and the support check.
- **Pin fit:** the koi's eye pins are 3.4 mm, from a koi-local constant,
  matching the 3.4 mm holes. The user's Roxi test print showed that the
  shared 3.0 mm pins are too loose. Changing the shared constant would
  change the penguin's STLs.
- **Hollow body:** a windsock is a hollow tube, so the koi is one too.
  - The open mouth is the footprint on the table.
  - The cable of the LED kit runs down the inside of the tube instead of
    through a channel.
  - The tube is closed at the top by a cone-shaped inner roof, steeper than
    45°, so it prints without supports. The roof carries the connector's peg
    holes and the cable hole.
  - The cable leaves through a small notch in the mouth rim at the back.
- **Stamps on a curved surface:** each stamp is a thin cutting tool that
  follows the tube's surface: a chain of small cones along the stroke,
  hulled pairwise and pointing into the wall. It is subtracted from the
  body, which gives flat floors and 45° walls, like the engravings on the
  penguin and Roxi.

### Alternatives Considered

- **A solid body with a cable channel**, like the penguin and Roxi. It would
  be heavier, would take longer to print, and would hide the windsock
  look of the open mouth.
- **Raised (embossed) scales.** The user chose stamped-in scales, which are
  easier to color with a pen and print cleanly on the vertical wall.
- **Separate fins**, pinned on. The user wants them printed as part of the
  body. They are shaped so that their undersides need no supports.
- **The tail, cut off and glued on.** It would sit inside the shade. The
  user wants it left out.

---

## User Flow

The model browser shows a new "Koi lamp" model:

1. **Assembled lamp stand** (`combined.stl`): the pink koi with white eyes. A thin fill on
   the stamp floors shows how they look once colored; the fill is in the preview
   only.
2. **Assembled with connector and shade** (`preview-with-connector.stl`):
   the same, plus grey stand-ins of the connector and the hanging shade.
3. **Print plate** (`koi-lamp.stl`) and one file per part.

---

## Tech Specs

### Body (phase 1)

- **Height:** 150 mm from the table to the top of the tube, without the
  connector.
- **Tube:** round and hollow, with a wall about 3 mm thick.
  - **Mouth:** about 58 mm outside. It has a rounded lip (a bead about
    3 mm thick) like the hoop of a windsock. The lip stands flat on the
    table and is the footprint.
  - **Head and belly:** slightly fuller above the mouth, widest (about
    62 mm) at about z 45.
  - **Top:** tapers gently to about 40 mm, just outside the lamp connection.
  - **Taper:** every outside slope is steeper than 45°, so the tube needs no
    supports.
- **Tail end and roof:** the tube is cut flat at the top.
  - The inside closes with a cone (at least 45°) that meets a solid top
    plate about 5 mm thick.
  - The connector stands on that plate. The top 15 mm of the tube sit
    under the shade.
- **Lamp connection:** from `stlkit.lamps`.
  - Two D peg holes in the top plate, 28 mm apart, as on the other lamps.
  - The cable hole uses the channel profile (19.6 × 22 mm) and goes
    through the top plate and the cone into the hollow inside.
  - The cable notch is the cable groove profile (3.0 × 3.5 mm), cut into
    the mouth lip at the back.
  - The connector stand-in check confirms that the connector sits on the
    top without overlapping the tube. The connector's base is about
    60 × 55 mm, so it may overhang the 40 mm round top a lot, under the
    shade.
- **Fins:** two pectoral fins, one on each side behind the head, at about
  z 55 to 85.
  - Each is a soft, rounded paddle, about 3 mm thick, that sweeps up and
    back toward the tail.
  - They stand out at most about 10 mm from the body.
  - They are fused with the body. Their undersides slope at 45° or steeper,
    so they print without supports.
- **Front and back:** the face looks forward (−y). The cable notch is at the
  back (+y).
- **Checks:**
  - The body is one printable solid.
  - The support check passes (0.5 mm² limit).
  - The connector does not overlap the body.
  - The balance point lies well inside the mouth ring.
  - Material and size are reported.
- **Files:**
  - `generate.py`, `project.json` ("Koi lamp", version 0.1),
    `part-body.stl`, `part-peg.stl` and a first `koi-lamp.stl` plate.
  - The webapp model list tests (`buildModels.test.ts`, `App.test.tsx`)
    expect the new model.

### Stamps and eye pockets (phase 2)

All stamps are 0.7 mm deep, with flat floors and 45° walls, and at least
1.2 mm wide, so a pen tip fits.

- **Scales:** overlapping rows of arcs, open toward the tail (upward).
  - They cover the body from behind the gill line up to the top edge
    under the shade.
  - The rows are offset by half a scale, like the reference photo.
  - The scales are about 12 mm wide and get slightly smaller toward the
    top, as the tube narrows.
  - The fins and their bases stay free of scales.
- **Gill line:** a sweeping curve behind the head, from the throat up
  behind each eye and over the back.
- **Mouth markings:** a curved lip line just above the mouth bead. Short
  whisker-like strokes go from the corners of the mouth back along the
  cheeks.
- **Fin rays:** 4 to 5 straight rays on each fin.
- **Eye pockets:** a shallow round recess (1.2 mm deep) on each side of the
  head at about z 30, with a 3.4 mm hole for the eye's pin.
- **Checks:** as in phase 1. In addition, every stamp leaves a wall at
  least 1.8 mm thick.

### Eyes, previews and plate (phase 3)

- **Eyes (2 parts, white):** flat discs about 20 mm across.
  - Each stands about 0.6 mm proud of the head at its center (the face
    is flat, so more toward the rim).
  - One big round pupil (about 11 mm across) is stamped in, 0.7 mm deep,
    for the pen. A small round highlight is left standing in it, so it
    stays white. There are no rings.
  - A 3.4 mm pin is part of each eye. It goes 3 mm into the body's hole and
    is glued.
  - The eyes are flat and print face down with the pin up. This follows
    the lesson from Roxi's eye: a dome showed layer steps, and a separate
    pin hole broke through.
- **Colored preview (`combined.stl`):**
  - The body is pink and the eyes are white.
  - A thin white film (0.1 mm) lies on the floor of every body stamp, and
    a dark one in the eye's pupil (not on the highlight). They are in the
    preview only.
- **Preview with connector:** the connector stand-in from `stlkit.lamps`
  and the hanging shade stand-in used for Roxi: a bell with a 66 mm top
  and a 150 mm rim, 90 mm high, with the rim 15 mm below the connector
  base.
- **Print plate:** the body upright, the 2 eyes face down and the 2 pegs.
  It must fit 220 × 220 mm.
- **Checks:**
  - No two parts overlap in the assembled or the preview file.
  - The support check passes.
  - The plate fits 220 × 220 mm.
- **`project.json`:** version 1.0, with the full description of parts,
  printing (pink body, white eyes, no supports, the eyes face down) and assembly.

---

## Implementation Phases

Stacked PRs. Each phase builds on the previous one, so they run one after
another.

### Phase 1: Koi body

- **Depends on:** nothing. Cannot run in parallel.
- Implements the hollow tube, the mouth lip, the cone roof and top plate,
  the fins, the lamp connection, the checks and the first plate (body and
  pegs).
- **Files:**
  - `models/koi-lamp/generate.py` (new)
  - `models/koi-lamp/project.json`
  - `models/koi-lamp/part-body.stl`
  - `models/koi-lamp/part-peg.stl`
  - `models/koi-lamp/koi-lamp.stl`
  - `webapp/src/models/buildModels.test.ts`
  - `webapp/src/App.test.tsx`
- **Size:** about 250 lines of Python plus generated STLs.

### Phase 2: Stamps and eye pockets

- **Depends on:** phase 1. Cannot run in parallel.
- Adds the surface-following stamp tool, the scales, the gill line, the
  mouth markings, the fin rays and the eye pockets. Regenerates the body.
- **Files:** `models/koi-lamp/generate.py`, `part-body.stl`, `koi-lamp.stl`,
  `project.json`.
- **Size:** about 200 lines of Python.

### Phase 3: Eyes, previews and plate

- **Depends on:** phase 2. Cannot run in parallel.
- Adds the two eyes with built-in pins, `combined.stl`,
  `preview-with-connector.stl`, the full plate, the overlap checks and the
  final `project.json`.
- **Files:** `models/koi-lamp/generate.py`, `part-eye-left.stl`,
  `part-eye-right.stl`, `combined.stl`, `preview-with-connector.stl`,
  `koi-lamp.stl`, `project.json`.
- **Size:** about 200 lines of Python.

### Phase 4: Japanese motifs

- **Depends on:** phase 3. Cannot run in parallel.
- Instead of scales everywhere, part of the body shows stamped motifs
  that stand for Japan. They are simple, original line drawings made with
  the same surface-following stamp tool and the same rules: 0.7 mm deep,
  strokes at least 1.2 mm wide, flat floors and 45° walls, so they can be
  colored with a pen.
- **Motifs:**
  - Osaka Castle (a stone base and four roofs with gables and upturned
    eaves), the largest, at the front centre
  - the three-story pagoda of Kiyomizu-dera with its ringed spire
  - a small torii gate
  - Tokyo Tower: legs curving in like a bell, an arch at the foot, the two
    decks, a few bands and the long antenna
  - five sakura blossoms, scattered by hand as small five-petal flowers
  - the lettering "F ♥ R" (bold stroke letters and a filled heart, about
    10 mm high and 26 mm wide) on the lower back, centred above the cable
    notch and clear of the bead of the mouth
- **Layout:**
  - The castle sits on the upper body above the gill line and the eye
    pockets, about 40 mm tall. The pagoda, the torii and Tokyo Tower are
    spread over the sides and the back of the upper body, about 25 to
    35 mm, whatever reads best.
  - The motifs have no visible frame. Each has an invisible keep-out zone
    that hugs its strokes; scales keep 1.2 mm of material from it.
  - The lettering sits below the scale field, in its own zone that starts
    above the lip bead and the notch; the lower limit stays for the motifs.
  - Blossoms float irregularly over the scale field, 11 to 14 mm across.
  - The fins and the eye pockets stay as they are.
- **Checks:** as in phase 2 (wall left, support, no stamps on the top
  face or in the connector holes). In addition, no two motifs overlap, none
  touches a fin, the gill line, an eye pocket or the top limit, and no
  stroke leaves a ridge of material thinner than 1.2 mm.
- **Files:** `models/koi-lamp/generate.py`, `koi-lamp.stl` (the print
  plate), `combined.stl`, `preview-with-connector.stl`, `project.json`. The
  single parts are not committed; they can be taken from the print plate.
- **Size:** about 250 to 300 lines of Python, mostly the motif outlines.

### Phase 5: Remove the plan

- **Depends on:** phases 1 to 4.
- Deletes this file.

---

## Open Questions and Assumptions

- **Mouth footprint:** the mouth lip alone (about 58 mm across) gives a
  wide, stable ring. The lamp's shade and connector are light, so a
  hollow koi of about 105 g should not tip over. Phase 1 checks the balance
  point with the connector on top.
- **Inside of the head:** a few mm of the inside are visible through the
  open mouth only from below. It is left plain.
- **Eye height:** about z 30, just above the mouth. Phase 2 may adjust it
  to the gill line.
- **Fin sizes and scale sizes** follow the photo by eye. They will be tuned
  in review against renders.
- **Third-party parts:** the connector and the shade are not committed. The
  previews only show simple stand-ins.
