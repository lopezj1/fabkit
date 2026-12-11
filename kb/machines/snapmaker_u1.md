# Snapmaker U1

Four-tool-changer FDM printer (Klipper), sliced with OrcaSlicer's CLI. Data: `spec/machines/snapmaker_u1/` (`machine.toml`: slicer apps and pinned versions, runtime, filament slots; `profiles/`: flattened slicer profiles; `reference/`: sample G-code). How it's used: `spec/machines/snapmaker_u1/README.md` and the pitfalls in `CLAUDE.md` (glibc 2.38 AppImage, never mix the Snapmaker fork's profiles with upstream, prime tower off, feed STL).

No aluminum-era numbers touch the printer; nothing here was reconciled.
