---
name: art_direction_and_concepting
description: Use when fixing a visual concept and its master prompt.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Art-Direction, Concept, Prompting, Consistency]
    category: design
    requires_toolsets: [file, coding]
---

# Art direction and concepting

Fixes one visual concept, its graphic metaphor, and a master prompt that keeps every piece
of the campaign in the same world: same light, same palette, same texture, same framing. It
does not lay out individual pieces (`visual_hierarchy_and_layout`) and does not generate the
final assets (`vector_and_asset_synthesis`).

## When to Use

- "dame un concepto", "busca el estilo", "necesito prompts para toda la campaña"
- A campaign spans 3+ pieces and they must look like siblings.
- Generated images look individually good but inconsistent together.
- Before generating the first asset, not after the tenth.

## Prerequisites

- The brief (`creative_brief_deconstruction`) and, if it exists, the brand tokens.
- `image_generate` for raster and `vision_analyze` for judging the result; `browser_exec`
  for reference boards screenshots.

## How to Run

```text
/art-direction-and-concepting define one concept and the master prompt for the pricing campaign
```

## Quick Reference

| Slot | What goes in it |
|---|---|
| Concept | One sentence: the idea, not the style |
| Metaphor | 1–3 graphic devices that can repeat across pieces |
| Palette | 3–5 brand hexes with their role |
| Light | Direction, quality (hard/soft), temperature |
| Texture | Film grain, paper, clean vector, halftone — pick one |
| Framing | Subject distance, angle, lens equivalent |
| Lock phrase | Verbatim sentence pasted into every prompt |
| Negative | What must never appear |

## Procedure

1. **Write the concept as a sentence about meaning**, not aesthetics: "pricing as physics —
   the same object at three scales". Style words are the output of the concept, not its
   definition.
2. **Choose 1–3 reusable graphic devices** (a shape, a crop rule, a colour pairing, a
   texture). Three pieces that share one device look like a system; ten random motifs do
   not.
3. **Build the master prompt with fixed slots**, in this order: subject → composition → light
   → palette (hex) → texture/finish → lens/framing → style lock. Fixed order makes diffs
   meaningful when you change one slot.
4. **Write the lock phrase verbatim** (`muted editorial still life, matte finish, 50mm,
   soft window light from camera left, warm neutral palette`) and reuse it character for
   character. Paraphrasing it is how consistency dies.
5. **Add a negative list**: no text in image, no logos, no extra fingers, no gradients, no
   neon. Generated text in images is unusable; add it later in vector.
6. **Keep palette in hex, not names.** "Terracotta" means ten different pigments.
7. **Iterate on one variable at a time** (light, then framing, then texture). Changing two
   makes the result unattributable.
8. **Judge with vision, not vibes**: `vision_analyze` the first three outputs and check the
   slots you specified (light direction, palette, texture, framing). Anything that drifts,
   tighten in the lock phrase.
9. **Freeze the concept** in a small file: concept sentence, devices, palette, lock phrase,
   negative list. Every later piece starts from that file, not from memory.

## Pitfalls

- **Style stacked as adjectives** ("modern, bold, premium, minimal") with no device behind
  it: the model averages them into beige.
- **Different lock phrase per piece.** The single most common cause of an inconsistent set.
- **Asking the model for typography.** Lettering in generated images is unreliable; compose
  text in SVG/HTML over the image.
- **Judging consistency from memory.** Compare outputs side by side, in one contact sheet.
- **One-off art with no repeatable device** that cannot extend to the next format.
- **Reference images with no citation.** Record where each reference came from and whether
  it may be used commercially.

## Verification

Put the first three generated pieces in one sheet and run `vision_analyze` on it: same light
direction, same palette family, same texture, same framing distance. If one slot differs
between pieces, the lock phrase is incomplete — fix it before producing more.
