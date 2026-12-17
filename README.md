# Deny Everything: The Cat on the Keyboard

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/xieerbtanm-ship-it/cat-keyboard-deny-everything/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/xieerbtanm-ship-it/cat-keyboard-deny-everything/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

A cat, caught mid-crime sitting on a computer keyboard. One paw is raised
in a "wasn't me!" gesture, wide innocent eyes locked on the viewer — while
the other paw is still planted on the glowing keys and the monitor behind
it glows with rows of keyboard-mash gibberish.

The picture is drawn entirely by code: pure Python standard library, no
external assets, no image libraries. A supersampled framebuffer with shape
helpers (ellipses, polygons, thick lines, arcs) renders the scene, then a
small zlib/struct PNG writer emits the final file.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # optional output path override
```

Output: one 1024×1024 PNG, well under 1 MiB, deterministic every run.

## License

MIT — see [LICENSE](LICENSE).
