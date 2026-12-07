# Christmas Cocoa Mugs

Five Christmas hot-chocolate mug designs (six cups) modeled in Blender 5.3, each based on a reference illustration and given its own added features.

**View in 3D in your browser:** https://jaigod.github.io/christmas-cocoa-mugs/

![All five designs](renders/hero.png)

## The designs

| | Design | Added features |
|---|---|---|
| <img src="renders/mug1.png" width="170" alt="Mug 1"> | **Classic Snowflake Swirl**: piped whipped cream, peppermint stick, candy cane, gingerbread cookies | Glowing gold star topper, gold rim |
| <img src="renders/mug2.png" width="170" alt="Mug 2"> | **Marshmallow Snowman**: marshmallow cloud on a snow-dusted saucer | Marshmallow snowman with scarf, carrot nose and twig arms |
| <img src="renders/mug3.png" width="170" alt="Mug 3"> | **Icing Drip**: marshmallow pile with icing running down the rim | Candy-cane handle, sprinkles, gingerbread star |
| <img src="renders/mug4.png" width="170" alt="Mug 4"> | **Folk-Art Twins**: red and green fluted cups with drizzle, holly and sugar pearls | Gold rims, gold star sprinkles, ribbon curls |
| <img src="renders/mug5.png" width="170" alt="Mug 5"> | **Nordic Reindeer**: tall mug with reindeer band, cinnamon, gift box, star anise, holly | Glowing tree lights, fairy-light string |

Every mug also has animated rising steam (96-frame loop).

## Music

The viewer's Music button cycles through off, carols and a track, and the lights glow with the sound.

- Carols: Jingle Bells and Deck the Halls (public domain), played as bells in code
- Track: The Nymph's Quest by Shane Ivers - https://www.silvermansound.com, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## What's in the repo

- `blender/ChristmasCocoaMugs.blend`: the scene (Eevee), with a `CocoaMugs` collection for the models and a `Stage` collection for the floor, lights and camera
- `models/christmas_cocoa_mugs.glb`: glTF export of all the mugs with the steam animation
- `renders/`: hero shot and one close-up per design
- `scripts/build_cocoa_mugs.py`: the Python script that builds the whole scene from scratch
- `audio/the-nymphs-quest.mp3`: the music track
- `index.html`: the three.js viewer served by GitHub Pages

## Rebuild it

```
blender --background --factory-startup --python scripts/build_cocoa_mugs.py
```

The script has a `ROOT` path at the top; change it to wherever you cloned the repo.

Made by Jaineil Rana.
