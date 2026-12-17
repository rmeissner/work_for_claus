# Plan: Penguin Lamp Body

Component: `models/penguin-lamp/`, `tools/stlkit` and `tools/requirements.txt`.

PR strategy: merge each

Execution mode: web; the assistant creates PRs, and only the user merges.

---

## Overview

Model the body of a table lamp as a cute, rounded penguin in the style of
Peso from the Octonauts (the user's reference: a Tonie figure). A lampshade
will sit on top of the penguin. The user shares how the shade and the lamp
parts connect only after seeing a render of the body, so the body is modelled
first, as a solid shape, and the lamp connection follows in a later phase.

Steps:

1. Add Blender (`bpy`) to the toolkit and a helper that turns Blender meshes
   into `manifold3d` solids for the existing export and checks.
2. Model the penguin body in Blender and export it as STL, with a colored
   assembled preview.
3. Add the lamp connection (shade mount, socket, cable path) from the user's
   details. Blocked until the user shares them.
4. Add a tail that keeps the lamp from tipping over backwards and carries the
   cable out.
5. Remove this plan.

---

## Architecture Decision

The user asked for Blender. The model is a `generate.py` like every other
model, but it builds the shapes with Blender's Python module `bpy`
(pip package, Blender 5.3, runs headless on Python 3.13 without installing
the Blender app). Blender is a good fit for the organic shape: subdivision
surfaces, smooth spheres and sculpt-like deformations give the soft toy look
that is hard to get from the 2D extrusions in `tools/stlkit`.

Blender only builds the meshes. A new helper in `tools/stlkit` reads each
evaluated Blender object (modifiers applied, triangulated) into a `Manifold`,
so the parts are unioned, checked (`stlkit.checks`) and written
(`write_stl`, `write_colored_stl`) the same way as in every other model.
This keeps the STL output deterministic and the assembled preview colored.

`bpy` is added to `tools/requirements.txt`, so CI regenerates the penguin and
compares the committed STLs like for every other model. The package is large
(about 1 GB installed); CI caches pip downloads already.

### Alternatives Considered

- **Export the STL with Blender's own exporter.** Simpler, but skips the
  manifold checks and the colored preview, and its output format may change
  between Blender versions.
- **Skip the CI check for the Blender model.** Keeps CI light, but the
  committed STL could drift from its script. The user chose the CI check.
- **Build it with `manifold3d` only.** No new dependency, but smooth
  organic shapes (head, flippers, beak) are much harder to model.

---

## User Flow

The model browser shows a new "Penguin lamp" model:

1. **Assembled preview** (`combined.stl`): the penguin in its colors (black
   back and head, white face and belly, yellow beak and feet, blue scarf and
   hat, white medic bag), like the reference figure.
2. **Print file** (`penguin-lamp.stl`): the same body as one solid part,
   standing on its feet.

---

## Tech Specs

### Shape (phase 2)

Proportions follow the reference figure; all dimensions are named
parameters, scaled from one overall height.

- **Height:** 180 mm without the hat (assumption, see open questions), on a
  base that fits Claus' 256 × 256 mm plate with a large margin.
- **Head:** large, slightly flattened sphere, about 55 % of the height and
  wider than the body. The white face mask is a heart-shaped area (point at the
  forehead) raised by about 0.6 mm, so it shows in the shape and can be painted.
- **Eyes:** two large round recesses in the face mask, about 1 mm deep, with a
  small raised highlight dot each. **Beak:** small, rounded yellow cone.
- **Body:** egg shape, narrower than the head, with a raised white belly
  patch. Two flippers lie flat against the sides of the body (no thin parts
  that stand off, so they print and do not break).
- **Scarf:** blue collar around the neck, with the chevron pattern engraved
  0.6 mm deep. Shaped as a cone that supports the underside of the head.
- **Feet:** two flat yellow feet with three toes each. Their underside and
  the body's bottom are cut flat on one plane, so the penguin stands and
  prints without a brim.
- **Hat:** small blue sailor hat, tilted, on top of the head, without the
  show's logo. It is a separate part in the preview; phase 3 decides whether
  it stays, because the shade mounts on top of the head.
- **Medic bag:** small white case standing beside the right foot, joined to
  the body by the flipper. Can be turned off with a parameter.
- **Solid:** the body is solid (no cavity, no cable path) until phase 3.

### Helper (phase 1)

`stlkit.blender` (new module):

- `reset_scene()`: empty the Blender scene, so `main()` gives the same
  result every time it runs.
- `to_manifold(obj) -> Manifold`: evaluate the object's modifiers, triangulate
  and convert its vertices and faces to a `Manifold`. Raises if the mesh is not
  closed (not a valid manifold).

Tests (`tools/stlkit/tests/test_blender.py`): a Blender cube and a UV sphere
with a subdivision modifier convert to manifolds with the expected volume
(within a tolerance) and bounding box; an open mesh (plane) raises.

### Printing

PLA, 0.2 mm layers, printed standing on its feet. The underside of the head
and the chin overhang more than 45° where the scarf does not support them;
the description says to use tree supports for them. The print is solid, so
about 15 % infill; the description gives the estimated material use.

---

## Implementation Phases

### Phase 1: Blender toolkit support

Depends on: none. Cannot run in parallel (phase 2 needs it).

- `tools/requirements.txt`: add `bpy==5.3.1`.
- `tools/stlkit/blender.py`: `reset_scene`, `to_manifold`.
- `tools/stlkit/tests/test_blender.py`: the tests above.
- `README.md`: mention that some models use Blender (`bpy`) and how large
  the install is.

### Phase 2: Penguin body

Depends on: phase 1.

- `models/penguin-lamp/generate.py`: build the parts in Blender, convert them
  with `to_manifold`, union them into the print body, run the printability
  checks, write `combined.stl` (colored) and `penguin-lamp.stl`.
- `models/penguin-lamp/project.json`: name "Penguin lamp", version "1.0",
  description (size, print settings, supports, material, that the lamp
  connection follows), both files.
- The PR shows rendered screenshots of the preview from the front, side and
  back, so the user can review the shape before sharing the connection
  details. Shape feedback is addressed in this PR.

### Phase 3: Lamp connection

Depends on: phase 2 (the approved body).

The lampshade (the penguin's head) screws onto a third-party "Loopy Lamp"
connector (MH001 kit). The connector stands on the neck top; its round hub
(39 mm) sits in the middle of the neck, held by two small D-shaped pegs. A USB
LED kit (cable, inline switch, USB plug) runs from the shade down through the
body. The connector files are third-party and are not committed; they are only
used to measure and to check the fit.

- `models/penguin-lamp/generate.py`:
  - **Scale:** one `SCALE` constant (40 / 35) multiplies the shape and layout
    dimensions, so the neck is 40 mm wide (95 mm high, 95 mm wide at the
    flippers). Fit and print dimensions stay as they are (pins, holes,
    clearances, gaps, engraving depth, flap thickness, bevels). The check for
    the neck width becomes 40 mm.
  - **Seat:** the neck top is one flat face (body, tummy and collar are flush
    there; neither the collar nor the tummy reaches onto the hub).
  - **Peg holes:** two D-shaped holes in the body, the same size as the
    connector's holes and those of the Loopy Lamp bodies (5.2 x 8.67 mm, as
    measured; a test print with 0.15 mm more was too loose), 28 mm apart, flat side to the front, 5 mm deep, at the
    connector's positions (the peg line is 2.5 mm behind the hub middle).
  - **Cable channel:** a rounded square (like the Loopy Lamp bodies: 22 mm
    deep, 7.3 mm in front of and 14.8 mm behind the peg line) straight down
    through the body to the underside, so it prints vertically without
    supports. It is 19.6 mm wide instead of 20 mm: that leaves 1.6 mm of wall
    to the peg holes, and the connector's 20 mm cable hole overhangs the
    channel by 0.2 mm per side, which does not matter for the cable.
  - **Feet:** the feet are cut away around the channel opening (channel plus
    1 mm), behind the toes, so the cable, switch and plug can pass out of the
    bottom and the feet look the same from the front.
  - **Groove:** a 3 mm wide, 3.5 mm high groove in the underside runs from the
    channel to the back edge, so the cable lies flat and leaves at the back.
    Its flat roof is a short bridge that `assert_supported` accepts.
  - Scaling moves where the layers fall, and two spots that passed the
    support check by luck no longer do: the hole for the pack pin gets a
    45 degree roof, and the tummy pins are placed so that the tip of their V
    starts on a layer.
- `models/penguin-lamp/project.json`: version "1.1", description with the
  connector, the cable channel, the peg holes, the new size and material
  estimate. All STL files are regenerated.
- **Pegs:** our own D-shaped peg (5.0 x 8.4 x 10 mm, 0.5 mm chamfers at both
  ends) as a build part `part-peg.stl`, two of them on the print plate. It fits
  the connector's holes and the peg holes in the neck (both 5.2 x 8.67 mm), and
  prints lying on its flat side without supports.
- `models/penguin-lamp/preview-with-connector.stl`: the colored assembled
  stand plus a simplified stand-in of the connector and its pegs in grey, built
  in `generate.py` from measured sizes (the third-party meshes stay out of the
  repository); preview only, it must not overlap the stand.
- **Verification** (a scratch script, not committed, as it needs the connector
  files): place the connector with its hub in the middle of the neck, the
  pegs in the holes; the pegs do not overlap the body, the connector rests on
  the neck top without overlap, and the minimum wall around the channel is
  1.6 mm. The PR shows renders from the front, back and below, and one with
  the connector and pegs placed on top.

### Phase 4: Tail

Depends on: phase 3.

The stand rests on the two feet and the medic pack, and its balance point is
only 19 mm in front of the back edge of that support, so a push from the front
tips it over backwards. A separate tail, like a penguin's, extends the support
to the back and carries the cable out.

- `models/penguin-lamp/generate.py`: `build_tail`, built from the finished
  body, so none of the existing parts change.
  - **Shape:** a funnel: the lower cone of a spinning top (a solid of
    revolution with a concave tractrix profile), cut in half along its axis.
    The axis starts at the bottom of the body, where the underside begins to
    rise, and runs back and down at about 11.6 degrees to touch the table about
    12 mm behind the back of the body. The half disc at the root (17 mm radius)
    sits against the lower back; the profile narrows with a big flare to a neck
    of 4.8 mm radius. The flat cut face is the underside, the curved half is
    the top, symmetric left and right. The root continues into the body and is
    trimmed by it (0.1 mm glue gap) and by the feet (0.2 mm). No wings or
    fillets.
  - **Fit:** it is glued on. A key (rib) on the root, 2.8 mm wide and 0.2 mm
    below the roof of the small groove (3.0 x 3.5 mm), slides into that groove
    from below and runs from just behind the channel to the back edge. The
    body is not changed.
  - **Cable:** the key fills the groove, so the cable comes down the channel,
    out between the feet, runs under the tail and into an arched channel 3.5 mm
    wide in the flat face, along the axis to the neck, where it ends as an
    arched opening with a wall of at least 1 mm.
  - **Print:** on its flat underside (rotated by the angle of the axis): the
    half cone needs no supports, and the roof of the channel is an arch of two
    steep slopes.
  - The tail joins `combined.stl`, the preview and the print plate; the
    generator checks that it overlaps no other part and prints the balance
    point and its distance to the edge of the support before and after.
- `models/penguin-lamp/project.json`: version "1.2", the tail in the parts
  and the assembly, new material estimate.

### Phase 5: Remove the plan

Depends on: phase 4. Deletes this file.

---

## Open Questions and Assumptions

- **Height:** assumed 180 mm without the hat; easy to change with one
  parameter. The lamp parts may set it in phase 3.
- **Lamp connection:** unknown until the user shares the details after the
  render (phase 3).
- **Hat:** kept for the look in phase 2; may be removed or turned into the
  shade mount in phase 3.
- **Logo:** the reference has the Octonauts logo on the hat and bag; the model
  leaves logos out and uses a plain cross on the bag instead.
- **Determinism:** the committed STLs must match byte for byte in CI. Blender
  builds the same meshes for the same inputs; if CI on another machine shows
  float differences, phase 1 rounds the vertices before building the
  manifold.
- **Personal use:** the penguin imitates a TV character for the user's own
  lamp; the model and its description don't use the show's name or logo.
