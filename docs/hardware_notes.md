# Notes for real hardware

The patch has only been run in an emulator. These are the changes that could matter on a console:

1. **More work RAM is used.** `1.BIN` grows into 0x0607D000-0x06081FFF (free until 0x0609A000) and `2.BIN` into 0x0606EAC0-0x06073FFF (free until the mission block at 0x06074000). `tools/build.py` stops if either limit is passed. Both areas stayed untouched in RAM dumps of the original game; they were not proven unused in every scene.
2. **VDP2 cycle register.** During missions the radio subtitle code writes 0x55EEEEEE to 0x25F80018 so that the CPU gets access slots to the VRAM bank that holds the helmet picture. If a console shows noise around the helmet when somebody speaks, look here first.
3. **Layer priority in the arrest ending.** The last scene of mission 3 hides the helmet layer (NBG1). When a subtitle is due there, the patch clears the helmet picture (0x25E40000, 0x1C000 bytes) and gives the layer priority 7 through the game's own SGL call. The clear is done by the CPU in one go, so a console may show a short hitch at that moment.
4. **Mission 3, hidden door.** Two words of `JSWAT03.BIN` (offsets 0xEC and 0xF4) are changed so that the scene on the second floor cannot wait for ever. The original has the same freeze in the emulator. A real CD drive probably has different timing and may never have shown it; nobody has checked.
5. **Files moved on the disc.** `1.BIN` and `2.BIN` no longer fit in their old places and now sit in the space the shorter staff roll left free (listed in `work/build/layout.json`). The game opens files by name, so nothing else refers to the old positions. Seek times change slightly.
6. **Sectors.** Every rewritten sector has fresh EDC/ECC and keeps its address and sub-header; the size of each track is the same as on the original disc.
7. **CD audio and movies** other than the staff roll and the title logo are untouched. Both new movies are Cinepak at the original size and frame rate with a lower data rate; no frame of the title movie is larger than the largest original one (21,424 against 21,624 bytes).
