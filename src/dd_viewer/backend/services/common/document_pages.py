"""Page templates for guide and detail documents (EXP-MON/DUN/HAM-001).

Monsters take 2 pages, dungeons and the whole town 3; a page grows when its content is long. Each
function asks the service behind the matching screen, so a document says what that screen says.
Sections carry a page number. Labels and values that are text keys are turned into words by the
panel. Weights are written as they are and never called odds.
"""
from dd_viewer.backend.normalization.codex_library import readable
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.models.document_export import BuiltEntry, DocSection, DocumentType
from dd_viewer.shared.models.monster import CORE_STATS, RESISTS

OWN = "alpha.document.section."
MON, DUN, HAM = "alpha.monster.", "alpha.dungeon.", "alpha.hamlet."
HAMLET_KINDS = ("town", "building", "district", "event")
WEIGHTS = "alpha.document.note.weights"


def _png(image):
    return image.png if image is not None and image.status == "PNG_READY" else None


def _kept(sections):
    return tuple(s for s in sections if s.rows or s.note)


class PageBuilder:
    """``ask(name, query)`` reads one query from the monster, dungeon or hamlet service; None when it finds nothing."""

    def __init__(self, ask, language):
        self.ask, self.language = ask, language

    def _read(self, service, screen, **filters):
        return self.ask(service, Query(f"{service}.{screen}", self.language, filters=filters))

    # -- monster ---------------------------------------------------------
    def monster(self, data_id, source, kind):
        d = self._read("monster", "viewer", id=data_id, source=source)
        if d is None:
            return None
        row, stats = d.row, dict(d.row.stats)
        image = self._read("monster", "image", id=data_id, source=source, path=d.image.file.path) if d.image else None
        core = sorted((k for k in stats if k not in RESISTS), key=lambda k: CORE_STATS.index(k) if k in CORE_STATS else len(CORE_STATS))
        basic = ((MON + "species", row.species), (MON + "types", ", ".join(row.enemy_types)), (MON + "size", row.size))
        skills = tuple((s.data_id, " · ".join([f"{k} {v}" for k, v in s.values]
            + (["effect " + ", ".join(e.data_id for e in s.effects)] if s.effects else []))) for s in d.skills)
        behaviour = {"OK": MON + "ai_note", "NONE": ""}.get(d.ai_status, OWN + "ai_not_read")
        build = self._read("monster", "build", id=data_id, source=source)
        appears = {}
        for e in build.encounters if build else ():
            rows = appears.setdefault((e.dungeon, e.slot), {})
            rows[f"{' + '.join(e.monsters)} ({e.chance})"] = None        # the same group of another level or source counts once
        named = {link.address.partition("id=")[2].partition("&")[0]: link.label for link in d.dungeon_links}
        sections = [
            DocSection(MON + "basic", tuple(r for r in basic if r[1]), note=MON + "image_note" if _png(image) else "", page=1),
            DocSection(MON + "stats", tuple((k, stats[k]) for k in core), page=1),
            DocSection(MON + "resists", tuple((k, stats[k]) for k in RESISTS if k in stats), page=1),
            DocSection(MON + "skills", skills, page=1),
            DocSection(OWN + "ai", tuple(d.ai), note=behaviour, page=2),
            DocSection(OWN + "encounters", tuple((f"{named.get(place, place)} · {DUN}kind.{slot}", " / ".join(rows))
                for (place, slot), rows in appears.items()), note=WEIGHTS if appears else "", page=2),
            DocSection(MON + "traits", tuple(d.traits), page=2),
            DocSection(MON + "links", tuple(("", link.label) for link in d.links), page=2)]
        if kind is DocumentType.DETAIL:
            effects = {e.data_id: " · ".join(f"{k} {v}" for k, v in e.facts) for s in d.skills for e in s.effects if e.found}
            sections += [DocSection(OWN + "effects", tuple(effects.items()), page=2),
                DocSection(MON + "siblings", tuple(("", link.label) for link in d.siblings), page=2)]
        return BuiltEntry(readable(row.name), row.name_status, row.data_id, row.source_label, "", _kept(sections), d.files, _png(image))

    # -- dungeon ---------------------------------------------------------
    def dungeon(self, data_id, source, kind):
        page = self._read("dungeon", "viewer", id=data_id, source=source)
        codex = self._read("dungeon", "codex", id=data_id, source=source) if page else None
        if codex is None:
            return None

        def rows(name, of=page):
            table = of.table(name)
            return [dict(zip(table.columns, r.cells)) for r in table.rows] if table else []

        def kinds(text):
            return ", ".join(DUN + "kind." + x for x in text.split(", ") if x)

        def grouped(name, label, text):
            out = {}
            for r in rows(name):
                out.setdefault(label(r), []).append(f"{r[text]} ({r['weight']})")
            return tuple((a, " / ".join(dict.fromkeys(b))) for a, b in out.items())

        def facts(r, *names):
            return " · ".join(f"{n} {kinds(r[n]) if n in ('quest_type', 'goal_type') else r[n]}" for n in names if r.get(n))
        quests = tuple((r["quest"], facts(r, "quest_type", "difficulty", "length", "goals", "reward")) for r in rows("plot_quests"))
        levels = {}
        for r in rows("generated_quests"):
            levels.setdefault(r["dungeon_level"], []).append(f"{kinds(r['quest_type'])} {r['length']} ({r['weight']})")
        sections = [
            DocSection(DUN + "table.basic", tuple((DUN + "field." + r["field"], r["value"]) for r in rows("basic")), page=1),
            DocSection(DUN + "table.unlock", tuple((DUN + "kind.generated" if r["quest"] == "generated" else r["quest"],
                facts(r, "needs", "dungeon_level")) for r in rows("unlock")), page=1),
            DocSection(DUN + "table.monsters", tuple((r["name"], " · ".join(x for x in (r["difficulty"], kinds(r["kind"])) if x))
                for r in rows("monsters", codex)), page=2),
            DocSection(DUN + "table.encounters", grouped("encounters", lambda r: " · ".join(x for x in (DUN + "kind." + r["kind"], r["difficulty"],
                r["condition"]) if x), "monsters"), note=WEIGHTS if rows("encounters") else "", page=2),
            DocSection(DUN + "table.props", grouped("props", lambda r: DUN + "kind." + r["pool"], "prop"), page=2),
            DocSection(DUN + "table.bosses", tuple((r["name"], r["place"]) for r in rows("bosses", codex)), page=3),
            DocSection(DUN + "table.plot_quests", quests, page=3),
            DocSection(DUN + "table.goals", tuple((r["id"], facts(r, "goal_type", "detail")) for r in rows("goals")), page=3),
            DocSection(DUN + "table.generated_quests", tuple((OWN + "dungeon_level · " + level, " / ".join(dict.fromkeys(found)))
                for level, found in levels.items()), note=WEIGHTS if levels else "", page=3)]
        image = next((p for p in (_png(i.image) for i in page.images) if p), None)
        return BuiltEntry(readable(page.name), page.name_status, page.dungeon_id, page.source_label, "", _kept(sections), page.files, image,
            "PNG_READY" if image else "MISSING")

    # -- town --------------------------------------------------------------
    def hamlet(self, what, data_id, source, kind):
        """The whole town, or one building, district or event."""
        d = self._read("hamlet", "viewer", kind=what, id=data_id, source=source)
        if d is None:
            return None
        image = None
        if what == "town":
            sections, image = self._town(source)
        else:
            sections = [self._section(s) for s in d.sections]
        return BuiltEntry(readable(d.item.name), d.item.name_status, d.item.data_id, d.item.source_label, readable(d.description or ""),
            _kept(sections), d.files, image)

    @staticmethod
    def _section(section, title="", page=0):
        rows = tuple((str(a), str(b)) for a, b in section.rows) or tuple(("", link.label) for link in section.links)
        # An empty comparison must not look like a difference.
        note = "" if section.title_key == HAM + "section.compare" and not section.rows else section.note_key or ""
        return DocSection(title or section.title_key, rows, note=note if rows else "", page=page)

    def _town(self, source):
        buildings, costs, districts, events = [], [], [], []
        for what in ("building", "district", "event"):
            found = self._read("hamlet", "viewer", kind=what)
            for item in [i for i in (found.items if found else ()) if i.source_id == source]:
                d = self._read("hamlet", "viewer", kind=what, id=item.data_id, source=source, path=item.path)
                if d is None:
                    continue
                name, about = readable(item.name), " ".join(readable(d.description or "").split())
                facts = " · ".join(f"{k} {v}" for k, v in item.summary)
                if what == "building":
                    buildings.append((name, " · ".join(x for x in (about, facts) if x)))
                    for s in d.sections:
                        if s.title_key == HAM + "section.unlock" and s.rows:
                            costs.append(DocSection(name, tuple((str(a), str(b)) for a, b in s.rows), page=2))
                        elif s.title_key == HAM + "section.tree" and len(s.rows) > 2:
                            tree = dict(s.rows[:1])
                            costs.append(DocSection(f"{name} · {tree.get('id', '')}", s.rows[2:], page=2))
                else:
                    (districts if what == "district" else events).append((name, " · ".join(x for x in (facts, about) if x)))
        whole = self._read("hamlet", "viewer", kind="town", id="town", source=source)
        tables = [self._section(s, page=3) for s in whole.sections if s.title_key == HAM + "section.town_table"] if whole else []
        placed = self._read("hamlet", "list", kind="town", id="town", source=source)
        town_map = placed.town_map if placed else None
        image = _png(town_map.background) if town_map else None
        return [DocSection(HAM + "section.buildings", tuple(buildings), page=1), *costs,
            DocSection(HAM + "section.districts", tuple(districts), page=3), *tables,
            DocSection(HAM + "kind.event", tuple(events), note=HAM + "note.chance" if events else "", page=3)], image
