# Offline pipeline example

These small, synthetic LS listings demonstrate opening a saved workspace,
finding I/O readers and writers, following calls and comparing revisions.
They contain no customer programs or controller data. They are analysis
fixtures, not compiled or commissioned robot programs.

1. Open `current` through **Workspace > Open backup/workspace** in the desktop app.
2. Inspect `CELL_MAIN` on **Programs**.
3. Use **Search / Analysis** to search `DI[12]` and inspect **Dependencies / Unused**.
4. On **Compare / Restore**, compare `baseline` with `current` and select a
   modified file. The newer revision changes the part-ready condition, motion
   speed and termination settings.

No connection or robot profile is needed. The media generation script exercises
these same GUI views and services using isolated local settings.
