# patches/

Fixes that make Motorola's 5.10 fogorow components build and run on 5.15.

The `fogorow kernel` workflow first runs `scripts/fogorow/import-motorola.py`,
which copies new Motorola/MediaTek files into the tree without overwriting any
5.15 file. It then applies every `*.patch` here with `git apply`, in name order.

- Make each patch against the tree as it is after the import, with `a/` and `b/` paths.
- Name patches `NNNN-area-short-description.patch`, for example
  `0001-mtk-pinctrl-port-to-5.15-api.patch`.
- One driver family per patch, so a broken one is easy to drop.
- Files the import skipped because 5.15 has its own version are listed under
  "DIFFERING FILES" in `import-report.txt` in the build-logs artifact.
