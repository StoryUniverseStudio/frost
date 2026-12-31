# Frost: notes for AI agents

Freezer frost for Blender and Cycles, soft and white or icy and hard, with tiny crystals that catch the light. There are no models here. `README.md` explains it to people.

**Read the [shared guide](https://github.com/StoryUniverseStudio/asset-format/blob/main/AGENT_GUIDE.md) first.** It covers getting, linking, changing and releasing any of our assets. This file covers only what is special about this one.

## Use it from Python

```python
import bpy

with bpy.data.libraries.load("Frost.blend", link=True, relative=False) as (src, dst):
    dst.materials = ['Frost', 'Hard frost']
material = dst.materials[0]
```

## What to rely on

- **Materials:** **Frost**, **Hard frost**.
- **UVs:** `UVMap`, where 1 unit is 1 metre.
- **Optional point attribute, 0 to 1:** `cavity`.
- **It's opaque.** Light goes a little way in, but nothing shows through.

## Change it

The script is `frost/make.py` in [Asset authoring](https://github.com/StoryUniverseStudio/asset-authoring). Change it there, make the Blender file again with its `build.py`, then follow the shared guide. Look at it close up and from a few metres away.
