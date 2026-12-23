"""Resource Manager > saved copy: files of one saved Workspace copy and the check before a change."""
from dataclasses import dataclass, field
from uuid import UUID

MOD_BUILDER_ADDRESS = "dd1://tools.mod_builder?make=last"    # the page there that was left
EXPORT_ADDRESS = "dd1://data.export"
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_COPY_BYTES = 64 * 1024 * 1024
ACTIONS = ("REPLACE", "ADD", "REMOVE")
# Shown to the user before the change; none of them blocks it.
WARNINGS = ("SIZE_DIFFERS", "ATLAS_USES", "OLD_LOC2")
REFUSALS = ("no_app_data", "copy_missing", "changed", "file_missing", "file_exists", "bad_path", "bad_value", "other_type",
    "unreadable", "too_large", "last_file", "same_content", "nothing_to_undo", "not_saved", "bad_edit", "no_image_tool",
    "bad_hero", "bad_slot", "slot_taken", "same_slot", "no_images", "not_a_skin",
    "nothing_added", "no_title", "bad_colour_name", "colour_in_base", "bad_text", "table_shape",
    "bad_font", "font_page_missing", "no_font_in_book", "bad_media", "bad_bank_name", "bad_event", "bad_set", "bad_effect")


@dataclass(frozen=True, slots=True)
class SavedFileRow:
    path: str
    group: str
    size_bytes: int
    dimensions: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class SavedCopyView:
    copy_id: UUID
    title: str
    saved_at: str
    token: str                      # state the next change must be based on
    files: tuple[SavedFileRow, ...]
    can_undo: bool = False


@dataclass(frozen=True, slots=True)
class SavedFileContent:
    row: SavedFileRow
    used_by: tuple[str, ...] = ()   # atlases of the copy that name this image
    image: object = None            # HeroImage-shaped PNG preview


@dataclass(frozen=True, slots=True)
class ChangeCheck:
    """A checked change. ``content`` is the exact bytes that applying it will store."""
    action: str
    copy_id: UUID
    token: str
    path: str
    before: SavedFileRow | None
    after: SavedFileRow | None
    warnings: tuple[str, ...] = ()
    used_by: tuple[str, ...] = ()
    content: bytes | None = field(default=None, repr=False)
    old_loc2: tuple[str, ...] = ()  # .loc2 files of the copy that Export would keep instead of this table
