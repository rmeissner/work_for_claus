# Plan: Roxi Lamp

Component: `models/roxi-lamp/` and `tools/stlkit`; `models/penguin-lamp/` only
moves shared code.

PR strategy: stacked

Execution mode: web; the assistant creates PRs, and only the user merges.

---

## Overview

A second kids' table lamp, after the penguin lamp: Roxi, an
original red one-eyed plush monster, modeled on a stuffed toy the user owns.
Roxi sits on the table with its legs forward. The lampshade sits on top of its
head on the same "Loopy Lamp" MH001 connector as the penguin, with the
cable of a "001" USB LED kit running through the body.

- The open eye and the tongue are separate parts that clip into the body
  and are glued.
- The mouth line and the crossed eye are engraved, so they can be colored
  with a pen.
- The ears and arms are separate parts, pinned and glued to the sides of the
  body. The lampshade hangs over the head like a bell, its rim 15 mm below
  the connector's base, and hides everything above that. So only the lower
  ends of the ears are modeled: they are cut off at the head top, and only
  their bulky end is attached, to the side of the head. The arms are one
  soft tube each, thicker at the hand.

Steps:

1. Move the lamp fittings the two lamps share from the penguin into
   `tools/stlkit`. The penguin's files stay byte-identical.
2. Model Roxi's body with the connector holes, the cable channel and the
   engravings.
3. Add the eye, tongue, ears and arms, the colored previews with the
   connector and the shade, and the print plate.
4. Remove this plan.

---

## Architecture Decision

The model is a new `models/roxi-lamp/generate.py` built with `manifold3d`, like
the penguin. Roxi is a rounded box with soft edges, so smooth hulls of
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
bell of the same size, hanging over the connector with its wide rim about
15 mm below the connector's base. It is used to check that the ears stay clear of the
shade.

### Alternatives Considered

- **Copy the fittings into the Roxi generator.** It avoids touching the
  penguin, but two copies of the tested fit could drift apart.
- **Ears and arms in one piece with the body.** That needs supports under
  them. The user chose separate parts pinned close to the body.
- **Print the black lines as black inlays.** This needs a multi-color
  printer or tiny parts. Engraving and a pen are simpler for kids.

---

## User Flow

The model browser shows a new "Roxi lamp" model:

1. **Assembled lamp stand** (`combined.stl`): Roxi in its colors. It is red,
   with a white eye, a pink tongue and black-filled engravings (the black
   fill is in the preview only).
2. **Assembled with connector and shade** (`preview-with-connector.stl`): the
   same, plus grey stand-ins of the connector and the shade.
3. **Print plate** (`roxi-lamp.stl`) and one file per part.

---

## Tech Specs

### Shape (phase 2)

All dimensions scale from one overall height. Proportions follow the toy.

- **Size:** about 110 mm from the table to the top of the head, without the
  connector. The body is about 88 mm wide and 60 mm deep, plus the legs. It
  is a little lower than the toy's, so that the shade's rim, which hangs
  15 mm below the connector's base, covers the top third of the eye.
- **Body:** one block for the head and body, as on the toy. It is a
  rounded box that is a little narrower at the top. It has soft, large-radius
  edges and slightly bulging sides.
- **Head top:** flat. It carries the connector, whose base is about
  60 × 55 mm. The edge rounds off outside that area.
- **Underside:** rounded like an olive, more to the sides than front to
  back: a large arc that turns into a 45° chamfer at the bottom, so Roxi
  stands on a small flat footprint and prints without supports or a brim.
- **Legs:** two short, rounded stubs at the bottom front, part of the body.
  They point forward, and their underside is on the same flat plane as the
  body's.
- **Engravings:** 0.8 mm deep, with 45° walls, like the penguin's chevrons,
  to be colored with a pen.
  - The mouth is one wide, slightly curved line across the face.
  - The crossed eye is an X on Roxi's left.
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
  domed front and a rim. It sits on Roxi's right.
  - The pupil and the outline are engraved for the pen.
  - A separate 3 mm pin joins it to the hole in the eye pocket's floor, and
    is glued. A clip on the back could not be printed without supports.
  - It prints face up.
- **Tongue** (pink): a small rounded tab that hangs below the mouth. A key
  on its back slides into the tongue slot. It prints flat.
- **Ears** (red, 2 parts): soft clubs, thin where they start under the
  shade at the head top, where they are cut flat. They arch outward, then
  come back in and end in a thick, rounded bulky end that touches the
  side of the head at the height of the mouth. Only that end is attached, with two
  3 mm pins, and glued. The thin part stands off the head.
  - The inner face of the bulky end follows the body.
  - They print standing on the bulky end, cut flat, without supports.
- **Arms** (red, 2 parts): one soft tube each, slim at the shoulder and
  thicker towards the hand. Both hang down, at the same height, the right
  one is the mirror of the left one.
  - The side facing the body is flat, and has two holes for pins. They
    are glued on with separate pins, like the eye (the pin is printed 5
    times: eye and four arm pins).
  - They print lying on that flat side.
- **Pegs:** 2, as for the penguin.

### Previews and checks (phase 3)

- **Colored preview:** the engravings get a thin black fill, in the preview
  only.
- **Connector and shade preview:** a grey connector stand-in and a grey
  stand-in of the shade, a bell over the connector.
- **Checks:**
  - The generator fails if any two parts overlap.
  - Every part must print without supports (`assert_supported`).
  - The ears must stay at least 3 mm from the connector and must not
    touch the shade.
  - `main()` prints the distance from the balance point to the edge of
    the footprint, like the penguin.
- **Print plate:** fits Claus' 220 × 220 mm plate.
- **Description:** the description in `project.json` gives the size, the
  connector and LED kit, the material estimate, the print orientation and
  the assembly steps, condensed like the penguin's.

### Printing

PLA, 0.2 mm layers, about 15% infill, no supports. The body prints standing
on its flat underside. The underside and the top edge are rounded at 45° or
less, so they need no support.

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

### Phase 2: Roxi body

Depends on: phase 1.

- New `models/roxi-lamp/` with `generate.py` and `project.json`.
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

- **Size:** the user first chose about 120 mm high. Later the head was made
  lower, so the shade covers the top of the eyes.
- **Ears and arms:** the user asked for them to be pinned close to the
  body. Later the user asked for ears that bend inward and attach only at
  their bulky end, and arms as one long tube that gets thicker towards the
  hand. Assumption: they are separate pinned parts.
- **Eye side:** assumption: the open eye is on the left as seen from the
  front, as on the toy.
- **Colors:** assumption: red (about RGB 200, 40, 40), white, and a
  light pink tongue. The user can print in any colors.
- **Shade:** the supplied shade files are not committed. Only a stand-in of
  the same size is in the preview.
- **Cable:** as for the penguin, the cable runs down the channel and out at
  the back through the underside groove. A tail is not planned: the sitting
  body has a wide footprint, and phase 3 reports its stability.
