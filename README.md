# figma-avatars

A drop-in set of avatars exported from the [Avatars Figma file](https://www.figma.com/design/bEerzIwtc21W9KDmZmQWSK/Avatars), organized for use in web apps as user profile pictures.

- **297** unique avatars across **26** groups
- **PNG** (artist source, typically 1024×1024 or 500×500) and a thin **SVG** wrapper for each
- Categorized by **shapes** (circle / square / pop-out), **people**, **profession**, **themed**, and **characters**
- Every avatar tagged with a **`kind`** (`person` / `animal` / `character`) and, where applicable, a **`subject`** (`cat`, `dog`, `bird`, `astronaut`, `police`, etc.)
- Each avatar has a friendly **`display_name`** (`Aisha`, `Marmalade`, `Officer Sofia`, `Batman`, …) for use in your UI
- Machine-readable [`manifest.json`](./manifest.json) maps every avatar to its file path, dimensions, Figma node IDs, and available render sizes

## What's actually in the shape groups

The three shape groups (Pop-out / Square / Circle) all share the same 1..77 numbering — same identity per number, different framing. Of the 77:

- **#01 – #66 are people**: 66 stylized 3D portraits intentionally varied across age, ethnicity (Black, White, East Asian, South Asian, Middle Eastern), hairstyle (curly, braids, blonde, rainbow, pink, blue, etc.), and accessories (hijab, turban, keffiyeh, beanie, cap, glasses, VR goggles, beard).
- **#67 – #77 are animals**: cats (#67, #69, #73, #74), dogs (#68, #72), goat (#70), birds (#71, #76), sheep (#75), and a rooster (#77). #68 and #69 even wear glasses.

The non-shape groups are straightforwardly themed: **people/** (Male, Female, Kids), **profession/** (Police, Doctor, Firefighter), **themed/** (Cosmic astronauts, Royal, Cat, Gold, two Kitty variants), and **characters/** (Will Smith, Tom Cruise, Batman, Mask, James McAvoy, Spiderman, Deadpool, Agent 47, Tyrion Lannister, Lama, SubZero).

Filter examples:

```ts
// just the human avatars
const humans = manifest.avatars.filter(a => a.kind === "person");

// just the cat avatars (shape #67/69/73/74 + themed cat/kitty groups)
const cats = manifest.avatars.filter(a => a.subject === "cat");

// every animal avatar regardless of group
const animals = manifest.avatars.filter(a => a.kind === "animal");

// look up a specific character by friendly name
const aisha = manifest.avatars.find(a => a.display_name === "Aisha");
```

Each avatar has a `display_name` for UI labels. The shape avatars share names across Pop-out/Square/Circle (same identity in each frame): `Maya`, `Nia`, `Ethan`, `Aisha`, `Finn`, … through to the animals — `Marmalade` (orange cat), `Professor` (dog with glasses), `Specs`, `Bjorn` (goat), `Pip` (bird), `Buddy`, `Shadow`, `Tigger`, `Cloud` (sheep), `Talon` (eagle), `Rocky` (rooster). Themed and profession sets get role-fitting names (`Nova`, `Cosmo`, `Orion`, `Vega` for the astronauts; `Officer Sofia`, `Dr. Reed`, `Hank` the firefighter; `Whiskers`, `Mittens`, `Felix` for the dressed-up cats; `Midas` for the gold guy). Edit [`scripts/display_names.json`](./scripts/display_names.json) and rerun `build_public_manifest.py` to change any of them.

## Folder layout

```
shapes/{circle,square,popout}/{png,svg}/circle-01.png …
people/{male,female,kids}/{png,svg}/male-01.png …
profession/{police,doctor,firefighter}/{png,svg}/…
themed/{cosmic,royal,kitty-red,kitty-cute,gold,cat}/{png,svg}/…
characters/{will-smith,tom-cruise,batman,mask,james-mcavoy,
            spiderman,deadpool,agent-47,tyrion-lannister,lama,subzero}/{png,svg}/…
manifest.json
examples/picker.html
scripts/   ← regeneration pipeline
```

## Quick use

### Plain HTML

```html
<img
  src="https://raw.githubusercontent.com/<your-user>/figma-avatars/main/shapes/circle/png/circle-01.png"
  alt="avatar" width="64" height="64"
  style="border-radius: 50%"
/>
```

### React picker (load from manifest)

```tsx
import manifest from "./figma-avatars/manifest.json";

const circles = manifest.avatars.filter(a => a.group_slug === "circle");

export function AvatarPicker({ onPick }: { onPick: (slug: string) => void }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 8 }}>
      {circles.map(a => (
        <button key={a.id} type="button" onClick={() => onPick(a.slug)}>
          <img
            src={`/avatars/${a.path_png}`}
            alt={a.slug}
            width={64} height={64}
            style={{ borderRadius: "50%" }}
          />
        </button>
      ))}
    </div>
  );
}
```

### Storing the user's choice

Save just the `slug` (e.g. `"circle-12"`) on the user record. Resolve it back to a file path at render time. Keeps your DB small and lets you reorganize files without breaking links.

```ts
const a = manifest.avatars.find(x => x.slug === user.avatar_slug);
return a?.path_png ?? "/avatars/shapes/circle/png/circle-01.png";  // fallback
```

### Live preview

Open [`examples/picker.html`](./examples/picker.html) — a self-contained demo that loads `manifest.json` and renders a tabbed picker for every group.

## A few things worth knowing

- **Square and Circle share artwork.** Both groups use the same 77 underlying portraits; the only difference is shape. Prefer `shapes/square/png/square-NN.png` + `border-radius: 50%` in CSS for the smallest payload, or use `shapes/circle/png/circle-NN.png` if you'd rather not apply CSS.
- **Pop-out is distinct.** Its bitmaps contain transparent areas where the character "pops out" of the circle, so they can't be reproduced with CSS alone.
- **Multi-size variants are collapsed.** The Figma file defines size variants like `Options=1, Size=1024x1024` / `512x512` / `256x256` — but each variant exports the same source bitmap. We ship one PNG per character; the `render_sizes` field in the manifest records the original size options.
- **SVG files are wrappers.** Since the artwork is raster, the SVGs are thin wrappers (`<image href="../png/…">`) that work alongside the PNGs. For Circle they include a `<clipPath>` so a standalone open still looks round.

## manifest.json shape

```jsonc
{
  "file_key": "bEerzIwtc21W9KDmZmQWSK",
  "figma_url": "https://www.figma.com/design/bEerzIwtc21W9KDmZmQWSK/Avatars",
  "exported_at": "2026-05-24T…Z",
  "count": 297,
  "with_png": 297,
  "with_svg": 297,
  "groups": { "circle": 77, "square": 77, "popout": 77, "male": 14, /* … */ },
  "avatars": [
    {
      "id": "2002:1481",
      "category": "shapes",
      "group": "Circle",
      "group_slug": "circle",
      "name": "Avatar=1",
      "slug": "circle-01",
      "width": 500,
      "height": 500,
      "path_png": "shapes/circle/png/circle-01.png",
      "path_svg": "shapes/circle/svg/circle-01.svg",
      "figma_ids": ["2002:1481"]
    },
    {
      "id": "2002:1637",
      "category": "people",
      "group": "Male",
      "group_slug": "male",
      "name": "Options=1, Size=1024x1024",
      "slug": "male-01",
      "width": 1024,
      "height": 1024,
      "path_png": "people/male/png/male-01.png",
      "path_svg": "people/male/svg/male-01.svg",
      "figma_ids": ["2002:1637", "2002:1639", "2002:1641"],
      "render_sizes": [1024, 512, 256]
    }
    /* … */
  ]
}
```

## Regenerating from Figma

The exporter scripts are checked in under [`scripts/`](./scripts/). To re-export from scratch:

```bash
# 1. Generate a Figma personal access token (read scope):
#    figma.com → Settings → Security → Personal access tokens
export FIGMA_TOKEN="figd_…"

# 2. Save the metadata dump (one canvas dump from the Figma MCP, OR a hand-crafted
#    request — see scripts/build_manifest.py for the expected XML shape).
#    Then build the avatar manifest:
python3 scripts/build_manifest.py figma_metadata.xml avatars.json

# 3. Fetch the full file (one /v1/files request) and the image-fills map.
curl -H "X-Figma-Token: $FIGMA_TOKEN" \
  "https://api.figma.com/v1/files/bEerzIwtc21W9KDmZmQWSK?geometry=paths&depth=4" \
  -o /tmp/figma_full_file.json
curl -H "X-Figma-Token: $FIGMA_TOKEN" \
  "https://api.figma.com/v1/files/bEerzIwtc21W9KDmZmQWSK/images" \
  -o /tmp/figma_image_fills.json

# 4. Resolve each avatar's imageRef → CDN URL locally (no API calls).
python3 scripts/extract_fills_from_dump.py \
  /tmp/figma_full_file.json /tmp/figma_image_fills.json \
  avatars.json avatars_with_fills.json

# 5. Download the raw bitmaps from Figma's S3 CDN (no rate limits — these are
#    pre-signed CDN URLs, not the rendering API).
python3 scripts/download_bitmaps.py avatars_with_fills.json .

# 6. Generate SVG wrappers and build the public manifest.
python3 scripts/build_svgs.py manifest.json .
python3 scripts/build_public_manifest.py avatars_with_fills.json manifest.json
```

> **About Figma's rate limit:** `/v1/images` (the on-demand rendering endpoint) enforces a strict cost-based quota. The pipeline above sidesteps it by reading raw image fills (`/v1/files/:key/images`), which is much faster and free of per-render limits.

## License & attribution

Avatar artwork: Figma Community asset — see [LICENSE](./LICENSE).
Scripts & tooling: MIT.

Original Figma file: <https://www.figma.com/design/bEerzIwtc21W9KDmZmQWSK/Avatars>
