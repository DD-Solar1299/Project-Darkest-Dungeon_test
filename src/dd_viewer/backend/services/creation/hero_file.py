"""One hero file (``<hero>.info.darkest``) taken apart into lines, changed, and written back whole."""
from dd_viewer.backend.parser.formats import parse_darkest


class HeroFile:
    """``lines`` = [[line name, [[field name, [raw values]], ...]], ...]; lines nobody changes keep their values as they were."""

    def __init__(self, sample):
        self.path = sample["path"]
        self.lines = [[n.name, [[f.name, [v.raw for v in f.values]] for f in n.fields]] for n in parse_darkest(sample["text"])[0]]
        self.combat = [x for x in self.lines if x[0] == "combat_skill"]
        self.skills = list(dict.fromkeys(map(self.ident, self.combat)))

    @staticmethod
    def get(line, key):
        return next((v for k, v in line[1] if k == key), [])

    @staticmethod
    def put(line, key, *new):
        """Replaces the field where it stands, or adds it at the end."""
        field = next((f for f in line[1] if f[0] == key), None)
        if field is None:
            line[1].append([key, list(new)])
        else:
            field[1] = list(new)

    @classmethod
    def ident(cls, line):
        return "".join(cls.get(line, "id")).strip('"')

    def levels(self, skill):
        return [x for x in self.combat if self.ident(x) == skill]

    def file(self):
        return {"path": self.path, "content": "".join(f"{name}: " + " ".join(" ".join(("." + k, *v)) for k, v in fields) + "\n" for name, fields in self.lines)}
