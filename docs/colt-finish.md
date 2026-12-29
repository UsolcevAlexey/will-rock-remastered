# Colt close-up pass (#17, #72)

Use Blender 4.5 in background mode with factory settings and --python-exit-code 1.
Keep the source and outputs under ignored local build folders.

1. Prepare build/weapon72/Parts.blend with tools/colt_review.py. Use the
   original separated mesh order and the matching build/pistol49/Game TGA set.
2. Run --python tools/colt_finish.py from the repository root. This produces
   matched before/after stills, the revised Parts.blend and 4096-square
   color, tangent normal and packed ORM textures under build/colt87.
3. Copy Arm.dds and arms.json from build/pistol53 into build/colt87.
   Run --python tools/arms_blender.py -- --detail build/colt87.
4. Run --python tools/check_arms.py -- --finish build to compare the
   eight Blender action curves and validate weights against build/weapon72.
   The earlier FP.blend must be present for this test.

The new metal details reuse atlas samples. The side controls are mirrored
from existing shapes at the corresponding dark markings. The grip preserves
the source artwork. Check the game material slot, opposite side, grip clearance
and distance meshes before replacing any UE content. This pass only produces
a local candidate for import.
