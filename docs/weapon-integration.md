# Pistol integration study

**Decision for prototyping.** Keep the campaign executable as the gameplay reference. Validate the new model in a standalone viewer first. A replacement mesh in the original game remains unverified. This study only read local files and includes no extracted assets.

## What the installed files establish

Paths below are relative to the game installation. The global model list in `levels/default.dsl` registers the weapon at line 22 and the pickup at line 23. Additional clip references appear in `levels/lev_5_2_citadel.dsl` and `levels/lev_10_4_zeus.dsl`.

| Database template | Evidence | Matching files in textures/weapons |
| --- | --- | --- |
| `pwp_clt.tpl` | Model_20, arm hierarchy and firing events | `new_gun1.pct` (512×512, 1 mip), `Arm01.pct` (1024×1024, 11 mips) |
| `pwp_clt_item.tpl` | Model_21, item effects | `lr_new_gun.pct` (256×256, 9 mips) |
| `pwp_clt_clip.tpl` | Separate clip template | `new_gun1.pct` |

All three PCT headers report format 12. None fits the existing converter's 512×512, ten-mip profile. The weapon texture has 131,072 bytes after its 86-byte header, consistent with one BC1 image. The model's material table names `new_gun1`, despite a separate `Colt02.pct` on disk. Eleven weapon templates contain an `arm01` reference. Confirm the actual file lookup in a disposable installation before making any material changes.

## Mesh and animation boundaries

The 354,313-byte weapon template uses little-endian section IDs and absolute end offsets. Its material section (341) starts at byte 34. The object hierarchy (240) occupies bytes 135–122238 inclusive. Walking nested object records found 88 nodes. For every mesh below, section 241 contains a count and 12 bytes per position. Section 262 contains a count and 34 bytes per triangle record. Each record had subrecords 255, 256 and 1, and all three position indices were in bounds.

| Node | Positions | Triangles | Observed hierarchy |
| --- | ---: | ---: | --- |
| obj15 | 128 | 198 | Parent of shell_source |
| obj19 | 198 | 296 | Parent of tip and obj20_nospec |
| obj20_nospec | 46 | 62 | Child of obj19 |
| clip | 24 | 38 | Child of locator2 |
| obj_47 | 6 | 4 | Child of clip |
| Arm_Left01_nospec | 440 | 864 | Left arm branch |
| Arm_Left2_nospec | 440 | 865 | Right arm branch |

The five non-arm meshes total 402 positions and 598 triangles. These are observed counts, not engine limits. The hierarchy suggests separate muzzle and ejection anchors. Their runtime roles, transforms and units still need confirmation. The same template contains the strings `PREPARE_TO_SHOOT`, `SHOOT`, `RECHARGE`, `FORCE_RECHARGE` and `TAKE_OFF`.

## Integration gates

1. Keep the new render model's frame, slide and magazine separate. Place named muzzle and ejection anchors. Check first-person silhouette, hand clearance and sights against a matched local reference.
2. Validate an unchanged TPL round trip byte for byte, then verify a small visual change in a separate copy. Preserve node order, transforms, animation channels, material indices and event timing. Confirm UV, normal and skinning data before changing topology.
3. Compare firing, reload, switch, pickup and save/load behavior on the first level. If the legacy format cannot support the target detail, evaluate drawing a separate visual model driven by existing game state before committing to a campaign port.
