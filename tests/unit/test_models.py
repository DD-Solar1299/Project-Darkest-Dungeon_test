"""Smoke tests for model construction — no game files required."""

from uuid import uuid4

from dd_viewer.shared.models.data_record import SourceType
from dd_viewer.shared.models.file_ref import FileRef, FileType
from dd_viewer.shared.models.hero import HeroData, SkinInfo
from dd_viewer.shared.models.relation import Relation, RelationType
from dd_viewer.shared.models.spine import SpineResourceSet, BoneInfo


def test_hero_data_defaults():
    h = HeroData(data_id="crusader", source=SourceType.BASE_GAME)
    assert h.data_id == "crusader"
    assert h.default_skin_id is None
    assert h.skins == []
    assert h.raw_data == {}


def test_relation_phase1_confidence():
    r = Relation(
        from_record_id=uuid4(),
        to_data_id="crusader",
        relation_type=RelationType.USES,
        evidence_type="direct_id",
        evidence_source="art.darkest",
        evidence_detail="skill.anim",
        confidence=1.0,
    )
    r.validate_phase1()


def test_file_ref_missing_not_invented():
    fr = FileRef(path="heroes/crusader/missing.png", exists=False, file_type=FileType.PORTRAIT)
    assert fr.exists is False


def test_spine_resource_set_empty():
    s = SpineResourceSet()
    assert s.animation_names == []
    assert s.spine_version is None


def test_bone_info_fields():
    b = BoneInfo(name="root", wx=0.0, wy=0.0, length=0.0, world_rotation=0.0)
    assert b.name == "root"
