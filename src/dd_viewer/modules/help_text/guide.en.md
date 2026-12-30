# DD Viewer guide

Browse Darkest Dungeon 1 game and mod data, translate it, and build and manage mods. Original game, mod and save files are only read; results always go to a new folder.

## 1. First start

1. Extract the ZIP and double-click `DD Viewer.exe` in the `DD Viewer` folder.
2. On the first start the program finds the installed original game, Black Reliquary, the original's `mods` and the Workshop mods as **default folders**, registers and reads them. It looks for the folder names in every Steam library, on any drive. Other screens can be used meanwhile, and the program also starts when nothing is found. The steps below are only needed for other folders.
3. Open Settings (gear, top right) and pick **CFG-02** (paths).
4. Choose the base game and select your game folder, usually `C:\Program Files (x86)\Steam\steamapps\common\DarkestDungeon`.
5. Preview it, then register and refresh. Large folders take a while, but you can pick and register other folders in the meantime. They are read in turn.
6. Add mods by dropping a mod folder or .zip on the Home page, or register them the same way. Picking the folder the mods are in (the game's `mods`, the Workshop's `262060`) finds every mod inside.
7. A game that runs on its own, such as Black Reliquary, is registered as a **base game** too. Select it in the list and press **Show this game** to switch. To register several games at once, use **Pick several** and hold Ctrl; they are listed by folder name. Picking the folder the games are in (`steamapps\common`) finds all of them too.
8. A pack that is copied over the game folder is registered as a **custom mod**. Mods in its own `mods` folder are found as well.

A default folder can be removed from the list like any other and then stays removed. **Find default folders** brings it back. If you register another copy of the game, that one is used.

Registered folders and what was read from them are kept, so everything is there after a restart. A folder that changed since is marked in the list; refresh it, or press **Read now** above the search results, to read only that one again. A new version has to read everything once more. If you moved a game or mod folder, select it and use **Connect moved folder**; favourites and mod lists are kept.

## 2. Getting around

- **Left menu**: click a group to open its pages.
- **(+)**: shortcut window. Pin a shortcut to keep it in the top bar.
- **Ctrl+Shift+F**: quick lookup, a small window that can stay on top of the game.
- **Search box**: type a name or ID. Recent searches, pages and matching items appear below; click one to open it, or press Enter for all results.
- **Lists**: picture, name, main values, source. Point at a row or open it to see its ID; the ID is written under the name only when two rows of one source would look the same. The picture box stays empty when the game files have no picture.
- **Hero card**: click a hero in the hero list. Click the name on the card to highlight it and show the guild background.
- **Arrows, bottom right**: back and forward.
- **Arrange page** on Home: hide or reorder its sections.

## 3. Where to go

| Goal | Page |
|---|---|
| Hero, monster, dungeon, curio, building data | The list and viewer in each group |
| Trinkets, quirks, diseases, skills, effects | Codex |
| Plan a hero build and share it as a file | Hero > Build |
| Mod order and conflicts | Tools > Mod Manager |
| Missing translations | Tools > Resource Manager > Texts |
| Images, skins, sounds, game screen layout | Tools > Resource Manager |
| A mod that changes one hero or monster | Settings page of that group |
| Merge several mods | Tools > Mod Creator > Merge Mods |
| Plan a large mod | Tools > Mod Creator > System & Overhaul Creation |
| Turn a mod into a DLC, compare a pack that changes the game folder | Tools > Mod Creator |
| Make a mod that also works in Black Reliquary | "Should also work in Black Reliquary" at the top of the screens that make mods |
| Use a Darkest Dungeon 1 mod in Black Reliquary | Tools > Black Reliquary Conversion |
| See whether a DLL mod fits this game, change its texts and values in a copy | Tools > DLL Edit |
| Guides and tables as documents | Tools > Document Export |
| Play history and challenges | Analysis & Research > Reports |

## 4. Making a mod

1. Edit in a group's settings page or in Data Files > Workspace Copy, then save the copy.
2. To merge mods, add them in Tools > Mod Creator > Merge Mods and settle conflicts in the preview.
3. Export in Data Files > Export Mod. If any file fails its check, nothing is written.
4. Copy the exported folder into the game's `mods` folder yourself.

**Black Reliquary Conversion** (Tools) makes a corrected copy of a Darkest Dungeon 1 mod for Black Reliquary. Copy it into that game's `mods` folder, turn the original off and the copy marked (BR) on. Convert again after an update of the mod or the game.

**Making mods with Black Reliquary in mind**: some original monsters, curios and quirks are not in Black Reliquary, and a mod that names one causes an error or a crash.

| Situation | Way |
|---|---|
| Making a new mod | Turn on **Should also work in Black Reliquary** at the top of the screens that make mods. When you check or save, it names what is missing and what to use instead. It only informs |
| Using an existing mod, or one that edits original files | **Convert a mod** makes a corrected copy |
| Needing something only the original has | **Supplement mod** (experimental): takes just the missing entries out of your own Darkest Dungeon 1. Keep it at the bottom of the mod list. Never confirmed in the game, and not to be shared |

Register both games first. The same guide is in Tools > Black Reliquary Conversion.

A DLC added to an estate cannot be removed. Ask the author before you share a result that contains someone else's mod.

## 5. Resource Manager and translation

Collect files in one **book**, edit them there and export the book as a mod. A book holds copies, so originals stay unchanged. The first tab, **Pictures**, shows the pictures of the game and your mods: click something in the contents to see its pictures on a board, double-click one to see it large like in a picture book, use **Add to comparison** to put several side by side, and **Use this picture** to put one into what you are making on the right. **Edit** crops, recolours and combines. **All files** finds files by name, source, resource type and group. The other tabs: texts (translation, text colours, fonts, word list, tone), sound and video or animation (replace with finished files), and game UI (position, size, colour). For AI translation, copy the request into any AI and paste the answer back; only the lines you pick go into the book.

## 6. Program language and look

In Settings > CFG-03 you can change the language, save the language file, translate it and open it again. The program starts in your computer's language. The 11 languages other than Korean and English were translated by Claude and not checked by native speakers, so some texts may read oddly. This guide is in Korean and English only. Colours, text size and the Home layout can be changed with a look add-on in Settings > CFG-08.

## 7. External AI and programs

Turn on the local API in Settings > CFG-09. It is off by default and starts with the next launch. The same page saves a connection file for Claude Desktop and copies the settings other AI programs need. Keep DD Viewer running while you use them. For things you ask often, use **Make an AI request** under the internal add-ons in Settings > CFG-08: it puts a button on the main page that shows a request to copy into the AI program. Saving and exporting always need you in the program.

## 8. Files and problems

Settings, saved copies, exports and logs are in `%LOCALAPPDATA%\DDViewer` (Linux: `~/.local/share/DDViewer`, macOS: `~/Library/Application Support/DDViewer`). Copy that folder to back it up. To update, replace only the program folder. Files made with Document Export go to your Downloads folder.

| Problem | Try |
|---|---|
| The exe does not start | Extract the ZIP; keep `_internal` next to the exe |
| "Windows protected your PC" | Check where you downloaded it, then More info > Run anyway |
| macOS says it cannot verify the program | Close it, then System Settings > Privacy & Security > Open Anyway |
| It does not start on Linux | Run `./dd-viewer` in a terminal and read the message; the start note in the package lists the packages it needs |
| Lists are empty | Register the base game in Settings > CFG-02 and refresh |
| Anything else | Help > Version & Updates > Report a problem |

## 9. Not available yet

Assembled Spine animation, playing most game voices (FMOD `.bank`), cutting sound or video, making new fonts, installing into the game folder, and Darkest Dungeon 2 data. On Linux and macOS only starting the program was checked, by automatic tests, not a real game installed there; DLL mods work only in the Windows game (on Linux, through Proton).

**Not tested in the game yet**: Make DLC, applying an overwrite package, copies converted for Black Reliquary, the supplement mod, a changed DLL, replaced fonts, game UI layouts, sounds, videos and animations, the hero transformation, disease and town event templates in System & Overhaul Creation (a transformation may freeze the game), and Combat Simulation results, which use candidate formulas. Merged mods, edited skins, maps and quests, and new heroes are waiting for a game test. Try results in a new save slot and back up your saves.

Unofficial fan-made tool, not a Red Hook Studios product.
