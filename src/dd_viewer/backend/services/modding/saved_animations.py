"""Finished animation sets and skill effects in a saved copy (Resource Manager > animation and effects).

A set takes the place of another one: its files get the names of the set it replaces. A skill can show another
effect; one of another actor is copied into this actor's fx folder. Sets are taken as they are, never edited.
"""
from pathlib import Path
from uuid import uuid4
from dd_viewer.backend.parser.animations import holds_name, rename_pages, skill_effects, write_effect
from dd_viewer.backend.resources.metadata import atlas_pages, png_size, spine_header_version
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.shared.models.game_animations import AnimationChange, SetFiles, actor_of, set_name
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES, MAX_FILE_BYTES
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.animation.check": {"access": "read", "summary": "Check replacing an animation set or a skill's effect"},
    "resource.animation.apply": {"access": "approved_write", "summary": "Store the checked animation change in the saved copy"},
}


class SavedAnimationService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def arts(self, copy_id):
        """{path in lower case: (path, bytes)} of the copy's own art files."""
        out = {}
        for f in self._resources.load(copy_id).files:
            if f.path.casefold().endswith(".art.darkest"):
                try:
                    skill_effects(f.content)
                except ValueError:
                    continue
                out[f.path.casefold()] = f.path, f.content
        return out

    @staticmethod
    def from_pc(picked):
        """A set on this computer: the skeleton, the atlas of the same name and its pictures in the same folder."""
        picked = Path(picked)
        name = picked.name

        def read(path):
            nonlocal name
            name = path.name
            if path.stat().st_size > MAX_FILE_BYTES:
                raise Refused("too_large", name)
            return path.read_bytes()
        try:
            skel, atlas = read(picked), read(picked.with_suffix(".atlas"))
            pages = tuple((p.name, read(picked.with_name(p.name))) for p in atlas_pages(atlas))
        except OSError as error:
            raise Refused("unreadable", name) from error
        except ValueError as error:
            if isinstance(error, Refused):
                raise
            raise Refused("bad_set", name) from error
        return SetFiles(picked.name, skel, atlas, pages)

    # -- checks -----------------------------------------------------------
    def check_replace(self, copy_id, token, target, old, new, *, title=""):
        """``target``: the AnimationSet replaced; ``old``: its SetFiles, or None when it is not complete; ``new``: SetFiles."""
        project, files = self._start(copy_id, token, title)
        written, warnings = self._placed(target.skel, target.atlas, [found for _, found in target.pages], new)
        if any(len(found) > 1 for _, found in target.pages):
            warnings.append(("MANY_SKINS", str(max(len(found) for _, found in target.pages))))
        if old is not None:
            before, after = spine_header_version(old.skel_raw), spine_header_version(new.skel_raw)
            if before != after:
                warnings.append(("SPINE_VERSION", f"{before or '?'} → {after or '?'}"))
            name = set_name(target.skel)
            if holds_name(old.skel_raw, name) and not holds_name(new.skel_raw, name):
                warnings.append(("NAME_MISSING", name))
        return self._write("REPLACE", project, target.skel, files, written, (*warnings, ("RIGHTS", "")))

    def check_effect(self, copy_id, token, path, shown, skill, field, name, bring=None, *, title=""):
        """``shown``: the art file's bytes. ``bring``: SetFiles of another actor's effect to copy in under ``name``."""
        project, files = self._start(copy_id, token, title)
        mine = next((f for f in files if f.path.casefold() == path.casefold()), None)
        if mine is not None and mine.content != shown:
            raise Refused("changed")
        try:
            content = write_effect(shown, skill, field, name)
        except ValueError as error:
            raise Refused("bad_effect", name) from error
        if content == shown:
            raise Refused("same_content", skill)
        written, warnings = {mine.path if mine else path: content}, []
        if bring is not None:
            actor = path[:len(actor_of(path))]
            if not actor:
                raise Refused("bad_effect", name)
            stem = f"{actor}/fx/{actor.rpartition('/')[2]}.sprite.{name}"
            if any(f.path.casefold() == stem.casefold() + ".skel" for f in files):
                raise Refused("file_exists", stem + ".skel")
            placed, warnings = self._placed(stem + ".skel", None, [], bring)
            written |= placed
            if set_name(bring.skel) != name.casefold():
                warnings.append(("OTHER_NAME", f"{set_name(bring.skel)} → {name}"))
            warnings.append(("RIGHTS", ""))
        return self._write("EFFECT", project, skill, files, written, tuple(warnings))

    def check_reset(self, copy_id, token, name, paths):
        """Take files of the copy out again, so the original ones count."""
        project, files = self._start(copy_id, token, "")
        wanted = {p.casefold() for p in paths}
        gone = tuple(f.path for f in files if f.path.casefold() in wanted)
        if not gone:
            raise Refused("file_missing", name)
        left = [f for f in files if f.path not in gone]
        if not left:
            raise Refused("last_file")
        return self._change("RESET", project, name, gone, (), left)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    # -- parts --------------------------------------------------------------
    @staticmethod
    def _placed(skel, atlas, places, new):
        """The new set's files under the names of the old one. ``places``: where each old picture is, one or more."""
        stem = skel[:-len(".skel")]
        try:
            pages = atlas_pages(new.atlas_raw)
            spine_header_version(new.skel_raw)
            sizes = [(p.name, p.size, png_size(raw)) for p, (_, raw) in zip(pages, new.pages, strict=True)]
            homes = []
            for i in range(len(pages)):
                homes.append(places[i] if i < len(places) and places[i] else
                    (((places[0][0].rpartition("/")[0] + "/") if places and places[0] else stem.rpartition("/")[0] + "/")
                        + stem.rpartition("/")[2] + (str(i + 1) if i else "") + ".png",))
            atlas_raw = rename_pages(new.atlas_raw, [h[0].rpartition("/")[2] for h in homes])
        except ValueError as error:
            raise Refused("bad_set", new.skel) from error
        written = {skel: new.skel_raw, atlas or stem + ".atlas": atlas_raw}
        for home, (_, raw) in zip(homes, new.pages):
            written |= dict.fromkeys(home, raw)
        return written, [("PAGE_SIZE", f"{name}: {w}×{h} → {a}×{b}") for name, (w, h), (a, b) in sizes if (w, h) != (a, b)]

    def _start(self, copy_id, token, title):
        if copy_id is None:
            return None, SavedBookService(self._resources).check_new(title).files
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project, project.files

    def _write(self, action, project, name, files, written, warnings):
        left = {p.casefold(): (p, raw) for p, raw in written.items()}
        out = []
        for f in files:
            found = left.pop(f.path.casefold(), None)
            out.append(WorkspaceFile(f.file_id, f.path, found[1], f.origin) if found else f)
        if all(a is b or a.content == b.content for a, b in zip(files, out)) and not left:
            raise Refused("same_content", name)
        out += [WorkspaceFile(uuid4(), p, raw) for p, raw in left.values()]
        return self._change(action, project, name, tuple(written), warnings, out)

    def _change(self, action, project, name, paths, warnings, files):
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", name)
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", name) from error
        return AnimationChange(action, name, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, paths, warnings, files)
