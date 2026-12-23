# DD Viewer guide

Browse Darkest Dungeon 1 game and mod data, translate it, and build and manage mods. Original game, mod and save files are only read; results always go to a new folder.

## 1. First start

1. Extract the ZIP and double-click `DD Viewer.exe` in the `DD Viewer` folder.
2. Open Settings (gear, top right) and pick **CFG-02** (paths).
3. Choose the base game and select your game folder, usually `C:\Program Files (x86)\Steam\steamapps\common\DarkestDungeon`.
4. Preview it, then register and refresh. Large folders take a while.
5. Register local, Steam Workshop or custom mods the same way.

Registered folders are remembered. After a restart, select the sources and refresh again, or press **Read now** above the search results.

## 2. Getting around

- **Left menu**: click a group to open its pages.
- **(+)**: shortcut window. Pin a shortcut to keep it in the top bar.
- **Ctrl+Shift+F**: quick lookup, a small window that can stay on top of the game.
- **Search box**: find by name or ID. Click the empty box for recent searches.
- **Arrows, bottom right**: back and forward.

## 3. Where to go

| Goal | Page |
|---|---|
| Hero, monster, dungeon, curio, building data | The list and viewer in each group |
| Trinkets, quirks, diseases, skills, effects | Codex |
| Plan a hero build and share it as a file | Hero > Build |
| Mod order and conflicts | Tools > Mod Manager |
| Missing translations | Tools > Resource Manager > Texts |
| Images, skins, sounds | Tools > Resource Manager |
| A mod that changes one hero or monster | Settings page of that group |
| Merge several mods | Tools > Mod Builder > Merge Mods |
| Plan a large mod | Tools > Mod Builder > System & Overhaul Creation |
| Turn a mod into a DLC, compare a pack that changes the game folder | Tools > Mod Builder |
| See whether a DLL mod fits this game, change its texts and values in a copy | Tools > DLL Edit |
| Guides and tables as documents | Tools > Document Export |
| Play history and challenges | Analysis & Research > Reports |

## 4. Making a mod

1. Edit in a group's settings page or in Data Files > Workspace Copy, then save the copy.
2. To merge mods, add them in Tools > Mod Builder > Merge Mods and settle conflicts in the preview.
3. Export in Data Files > Mod Export. If any file fails its check, nothing is written.
4. Copy the exported folder into the game's `mods` folder yourself.

**Convert for Black Reliquary** (Tools) makes a corrected copy of a Darkest Dungeon 1 mod for Black Reliquary. Copy it into that game's `mods` folder, turn the original off and the copy marked (BR) on. Convert again after an update of the mod or the game.

A DLC added to an estate cannot be removed. Ask the author before you share a result that contains someone else's mod.

## 5. External AI and programs

Turn on the local API in Settings > CFG-09. It is off by default and starts with the next launch. The same page saves a connection file for Claude Desktop and copies the settings other AI programs need. Keep DD Viewer running while you use them. Saving and exporting always need you in the program.

## 6. Files and problems

Settings, saved copies, exports and logs are in `%LOCALAPPDATA%\DDViewer`. Copy that folder to back it up. To update, replace only the program folder.

| Problem | Try |
|---|---|
| The exe does not start | Extract the ZIP; keep `_internal` next to the exe |
| "Windows protected your PC" | Check where you downloaded it, then More info > Run anyway |
| Lists are empty | Register the base game in Settings > CFG-02 and refresh |
| Anything else | Help > Version & Updates > Report a problem |

## 7. Not available yet

Assembled Spine animation, most game voices (FMOD `.bank`), installing into the game folder, and Darkest Dungeon 2 data. 

**Not tested in the game yet**: Make DLC, applying an overwrite package, copies converted for Black Reliquary, a changed DLL, the hero transformation, disease and town event templates in System & Overhaul Creation (a transformation may freeze the game), and Combat Simulation results, which use candidate formulas. Merged mods, edited skins, maps and quests, and new heroes are waiting for a game test. Try results in a new save slot and back up your saves.

Unofficial fan-made tool, not a Red Hook Studios product.
