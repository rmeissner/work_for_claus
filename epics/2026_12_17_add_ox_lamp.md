# Plan: Ox Lamp

Component: `models/ox-lamp/` and `tools/stlkit`; `models/penguin-lamp/` only
moves shared code.

PR strategy: stacked

Execution mode: web; the assistant creates PRs, and only the user merges.

---

## Overview

A second kids' table lamp, after the penguin lamp: Ox (also called Oxi), the
green plush monster from UglyDolls, from the user's reference photo. Ox
sits on the table with his legs forward. The lampshade sits on top of his
head on the same "Loopy Lamp" MH001 connector as the penguin, with the
cable of a "001" USB LED kit running through the body.

- The open eye and the tongue are separate parts that clip into the body
  and are glued.
- The mouth line and the crossed eye are engraved, so they can be colored
  with a pen.
- The ears and arms are separate parts, pinned and glued close against the
  body. They don't stick out, but they keep Ox's outline recognizable.

Steps:

1. Move the lamp fittings the two lamps share from the penguin into
   `tools/stlkit`. The penguin's files stay byte-identical.
2. Model Ox's body with the connector holes, the cable channel and the
   engravings.
3. Add the eye, tongue, ears and arms, the colored previews with the
   connector and the shade, and the print plate.
4. Remove this plan.

---

## Architecture Decision

The model is a new `models/ox-lamp/generate.py` built with `manifold3d`, like
the penguin. Ox is a rounded box with soft edges, so smooth hulls of
ellipsoids and rounded boxes give the plush look without Blender sculpting.
`stlkit.blender` stays available for any shape that needs it.

The penguin's lamp fittings are needed again unchanged. They are the D-shaped
peg holes, the printed pegs, the cable channel profile, the 3 mm glue pins,
the connector stand-in for the preview, the stability check and the
material estimate. Phase 1 moves them into a new module `stlkit.lamps`, so
both lamps use one copy and their fit stays the same. The fit was tested by
the user's prints. Only the shared code moves: the penguin's STLs must stay
byte-identical, and CI checks that.

The supplied lampshade ("Smooth Lampshade", 150 mm wide at the top, 66 mm at
the bottom, 90 mm high) is third-party and is not committed. Like the
connector, it is shown in a preview as a simple stand-in: a thin-walled
frustum of the same size. It is used to check that the ears stay clear of
the shade.

### Alternatives Considered

- **Copy the fittings into the Ox generator.** It avoids touching the
  penguin, but two copies of the tested fit could drift apart.
- **Ears and arms in one piece with the body.** That needs supports under
  them. The user chose separate parts pinned close to the body.
- **Print the black lines as black inlays.** This needs a multi-color
  printer or tiny parts. Engraving and a pen are simpler for kids.

---

## User Flow

The model browser shows a new "Ox lamp" model:

1. **Assembled lamp stand** (`combined.stl`): Ox in his colors. He is green,
   with a white eye, a pink tongue and black-filled engravings (the black
   fill is in the preview only).
2. **Assembled with connector and shade** (`preview-with-connector.stl`): the
   same, plus grey stand-ins of the connector and the shade.
3. **Print plate** (`ox-lamp.stl`) and one file per part.

---

## Tech Specs

### Shape (phase 2)

All dimensions scale from one overall height. Proportions follow the photo.

- **Size:** 120 mm from the table to the top of the head, without the
  connector. The body is about 80 mm wide and 60 mm deep, plus the legs.
- **Body:** one block for the head and body, as in the photo. It is a
  rounded box that is a little narrower at the top. It has soft, large-radius
  edges and slightly bulging sides.
- **Head top:** flat. It carries the connector, whose base is about
  60 × 55 mm. The edge rounds off outside that area.
- **Underside:** cut flat, so Ox stands and prints without a brim.
- **Legs:** two short, rounded stubs at the bottom front, part of the body.
  They point forward, and their underside is on the same flat plane as the
  body's.
- **Engravings:** 0.8 mm deep, with 45° walls, like the penguin's chevrons,
  to be colored with a pen.
  - The mouth is one wide, slightly curved line across the face.
  - The crossed eye is an X on Ox's left (the right side in the photo).
- **Pockets:** in the face for the eye and the tongue.
  - The eye pocket is a shallow round recess with a central hole for the
    eye's clip.
  - The tongue pocket is a slot just below the middle of the mouth line.
- **Pin holes:** 3 mm holes for the ears and arms. They use the same
  pin and hole sizes as the penguin.

### Lamp connection (phase 2)

These are the same as the penguin and come from `stlkit.lamps`.

- **Peg holes:** two D-shaped holes, 5.2 × 8.67 mm and 5 mm deep, 28 mm
  apart, in the head top. The printed pegs are 5.0 × 8.4 × 10 mm.
- **Cable channel:** a 19.6 × 22 mm rounded square straight down through
  the body.
- **Cable groove:** 3.0 × 3.5 mm, in the underside from the channel to the
  back.
- **Clearance:** the connector must sit on the head top without
  overlapping the body. The check reuses the penguin's connector stand-in.

### Attached parts (phase 3)

- **Open eye** (white): a disc about 30 mm across and 3 mm thick, with a
  domed front and a rim. It sits on Ox's right (the left side in the photo).
  - The pupil and the outline are engraved for the pen.
  - A short round clip on the back pushes into the eye pocket's hole and is
    glued.
  - It prints face up.
- **Tongue** (pink): a small rounded tab that hangs below the mouth. A key
  on its back slides into the tongue slot. It prints flat.
- **Ears** (green, 2 parts): long rounded ears. They droop down along the
  sides of the head instead of standing up, so they stay clear of the
  shade.
  - Their inner face follows the body.
  - They are held by two 3 mm pins each, and glued.
  - They print on their flat inner side.
- **Arms** (green, 2 parts): short arms against the lower sides of the
  body. In the photo one arm waves; here the waving hand only lies a little
  higher against the side.
  - They are held by two pins each.
  - They print flat.
- **Pegs:** 2, as for the penguin.

### Previews and checks (phase 3)

- **Colored preview:** the engravings get a thin black fill, in the preview
  only.
- **Connector and shade preview:** a grey connector stand-in and a grey
  shade stand-in.
- **Checks:**
  - The generator fails if any two parts overlap.
  - Every part must print without supports (`assert_supported`).
  - The ears must stay at least 5 mm from the shade.
  - `main()` prints the distance from the balance point to the edge of
    the footprint, like the penguin.
- **Print plate:** fits Claus' 220 × 220 mm plate.
- **Description:** the description in `project.json` gives the size, the
  connector and LED kit, the material estimate, the print orientation and
  the assembly steps, condensed like the penguin's.

### Printing

PLA, 0.2 mm layers, about 15% infill, no supports. The body prints standing
on its flat underside. The top edge is rounded at 45° or less, so it needs no
support.

---

## Implementation Phases

### Phase 1: Shared lamp fittings

Depends on: none.

- New `tools/stlkit/lamps.py` with code moved from
  `models/penguin-lamp/generate.py`:
  - the D-shape and peg-hole profile and the printed peg;
  - the channel profile;
  - the 3 mm pin and hole profiles;
  - the connector stand-in and its clearance check;
  - `balance_point`, `support_edges` and `material_grams`.
  Each takes its dimensions as module constants (the tested fit) or as
  arguments.
- `models/penguin-lamp/generate.py` imports them. Every penguin STL stays
  byte-identical.
- Tests in `tools/stlkit/tests/test_lamps.py`: peg-hole and peg sizes, the
  channel profile area, and that the stand-in connector is a valid, non-empty
  solid.

### Phase 2: Ox body

Depends on: phase 1.

- New `models/ox-lamp/` with `generate.py` and `project.json`.
  - The body has its legs, flat head top, engravings, eye and tongue
    pockets, pin holes, connector peg holes, cable channel and groove.
  - The two printed pegs.
  - A print plate with the body and the pegs, and `combined.stl`.
- Checks: the body is one solid, prints without supports, and the
  connector stand-in sits on the head top without overlapping it.

### Phase 3: Eye, tongue, ears, arms and previews

Depends on: phase 2.

- The eye, tongue, ears and arms in `generate.py`.
- The colored previews: the assembled stand, and the stand with the
  connector and the shade stand-ins.
- The full print plate and the part files.
- The stability and clearance output.
- The full `project.json` description.

### Phase 4: Remove the plan

Depends on: phase 3. Deletes this file.

---

## Open Questions and Assumptions

- **Size:** the user chose about 120 mm high.
- **Ears and arms:** the user asked for them to be pinned close to the
  body. Assumption: they are separate pinned parts, with the ears drooping
  down the sides of the head.
- **Waving arm:** assumption: the waving arm is shown by its higher position
  only, not raised away from the body.
- **Eye side:** assumption: the open eye is on the left as seen from the
  front, as in the photo.
- **Colors:** assumption: green (about RGB 90, 190, 60), white, and an
  orange-pink tongue. The user can print in any colors.
- **Shade:** the supplied shade files are not committed. Only a stand-in of
  the same size is in the preview.
- **Cable:** as for the penguin, the cable runs down the channel and out at
  the back through the underside groove. A tail is not planned: the sitting
  body has a wide footprint, and phase 3 reports its stability.
