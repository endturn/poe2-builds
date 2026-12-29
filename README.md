# Low-button builds

Path of Exile 2 build guides for the guild, published as a static site from `docs/`.

Each build is one JSON spec in `builds/`. A headless copy of Path of Building for PoE 2
checks the spec (passive points, gem and gear requirements, Spirit, resistances) and
computes its stats; `tools/build_site.py` then writes the pages, the in-game Build Planner
files and the Path of Building codes.

## Set up

    tools/pob/setup.sh        # fetches Path of Building PoE 2 into .cache/pob (needs git, gcc, luajit)

## Work on a build

    tools/q Witch Lich search "curse"     # look things up in the game data
    tools/compile lich                    # check builds/lich.json, results in out/lich/
                                          # (reuses the saved result if the build has not changed; --force recompiles)
    tools/build_site.py --verify          # rebuild docs/ and round-trip every file through Path of Building

`tools/AUTHORING.md` describes the spec format and the rules a build has to meet.

## Publish

In the repository's GitHub settings, set Pages to deploy from the `docs/` folder of the
default branch. The site has no build step on GitHub's side.
