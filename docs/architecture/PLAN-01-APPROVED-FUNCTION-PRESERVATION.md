# Approved function preservation — pass 1
2026-12-04. REM-02/08 priority per user. Compare historical confirmed functions and conditions, not ID alone. Sources: https://app.notion.com/p/40fc68f5db4c800bb5f7d7c5df8a50af ; https://app.notion.com/p/40fc68f5db4c81b682c8f0b55012fd0d ; current https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1 ; https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926 ; common https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049 ; UI https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1 ; decisions https://app.notion.com/p/424c68f5db4c816d9a5ae61032342277.
| Historical function | Current | Disposition |
|---|---|---|
| Grid 6 / horizontal | HL001 D09 | retained responsive |
| standing image / render fallback | HL002 D08 | retained |
| bottom right name | HL003 | retained |
| card popup | HL004 HC001 | retained |
| name/localization/ID/alias search | HL005 D07 | retained |
| stats/trinkets/effects/dialogue/skin/reverse sorting | HL006 D01/02 | retained |
| all four sources and owned heroes | HL007 D04 | retained |
| current card only highlight/background | HC001 D10 | retained |
| guild header fallback and four toggles | HC002/003 | retained |
| eight stats and eight resistances 4x2 | HC004/005 | retained |
| five destinations | HC006 D11 | renamed retained |
| full mod or related files | HC007 D12/13 | retained with base game restriction |
| source protection / evidence / backend parsing | common hero | retained |
| dropdown roster portrait and name | REQ-HERO010–012 | retained |
| basic info and raw/source/user/related | REQ-HERO020 | retained |
| skin list/selection/default/portrait | REQ-HERO030–033 | retained |
| skill/action actual relationship | REQ-HERO040–043 | retained |
| skel/atlas/png/fx actual animation | REQ-HERO050–052 | retained |
| play/pause/stop/reset/loop/speed/seek, time-based | REQ-HERO060–061 | retained |
| flip/bones/background/pan/zoom/keyboard | REQ-HERO070–082 | retained group |
| vector excluded | REQ-HERO072 | retained exclusion |
| file metadata/read-only/open | REQ-HERO090–092 | retained |
| drop workspace, skip/notify, explicit overwrite review | REQ-HERO100–102 | retained |
| skill launch/target | HV-RANGE001–003 | restored |
| sidebar collapsed icon click/tooltip | UI-MASTER | retained |
| shortcut edit/reset/save/conflict/no arbitrary reassignment | K01–37 | retained |
| shortcut global enable/disable including OFF execution suppression | historical REQ-GLOBAL section 5-1 | not explicit in inspected K01–37; check other current common docs before declaring omission |
| Help guide topics and extensible images/GIF/video/links | historical REQ-GLOBAL section 1 | not located in inspected UI-MASTER; check other common docs |
| user image customization and original separation | historical REQ-GLOBAL section 3 | H01 covers home image only; full scope not established |
| UI txt language file | L03 JSON UTF-8 | changed format; check latest approval and translator workflow separately |
| favorite menu/data and tabs | DEC-UI002 T09/10 | retained; FAV004 exact original unknown |
HERO-VIS001–005 exact individual definitions still unknown; do not assign arbitrary IDs. Hero group comparison is not exhaustive across all historical documents. Common candidates require further source comparison. No actual tests, no approved source edits. Remaining REM01–09 open.