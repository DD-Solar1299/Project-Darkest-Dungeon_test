"""Source-bound role resolution and byte re-observation; synthetic PNGs only."""
import struct,zlib
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def png(rgb):
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00"+rgb))+chunk(b"IEND",b"")

def test_exact_hero_roles_and_stale_read(tmp_path):
    s=create_read_session()
    try:
        def run(c):return s.execute(c,lambda:False)
        def register(name,standing):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            (folder/"alpha.info.darkest").write_text("id_index: .index 0",encoding="utf-8")
            (folder/"alpha_guild_header.png").write_bytes(png(b"\x01\x02\x03"))
            (folder/"alpha_guild_header1.png").write_bytes(png(b"\x00\x00\x00"))
            (folder/"alpha_A").mkdir()
            (folder/"alpha_A"/"alpha_portrait_roster.png").write_bytes(png(b"\x04\x05\x06"))
            (folder/"alpha_A"/"anim").mkdir()
            (folder/"alpha_A"/"anim"/"alpha.sprite.idle.png").write_bytes(png(b"\x07\x08\x09"))
            if standing:
                (folder/"alpha_standing.png").write_bytes(png(b"\x0a\x0b\x0c"))
            preview=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            ref=run(ReadCommand(R.REGISTER,token=preview.token,confirmed=True)).data.refresh_ref
            assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
            return ref,folder
        first,folder=register("first",True)
        second,_=register("second",False)
        def rows():
            result=run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),
                source_types=(SourceType.LOCAL_MOD,)))
            assert result.status is ResultStatus.PARTIAL
            return {row.record_ref.source_id:row.images for row in result.data.items}
        observed=rows()
        a,b=observed[first.source_id],observed[second.source_id]
        assert a.standing.status=="PNG_READY" and a.standing.png==png(b"\x0a\x0b\x0c")
        assert a.guild_header.status=="PNG_READY" and a.guild_header.ref.path.endswith("alpha_guild_header.png")
        assert len(a.roster)==1 and a.roster[0].palette=="A" and a.roster[0].png is None
        assert b.standing.status=="MISSING" and b.standing.png is None and b.render_status=="BLOCKED_A03"
        assert a.standing.ref.source_id==first.source_id and b.guild_header.ref.source_id==second.source_id
        (folder/"alpha_standing.png").write_bytes(png(b"\x00\x00\x00"))
        assert rows()[first.source_id].standing.status=="STALE"
        assert rows()[second.source_id].standing.status=="MISSING"
        # A corrupt image cannot be promoted to a verified portrait; the
        # standing role remains isolated and other hero data still queryable.
        (folder/"alpha_standing.png").write_bytes(b"not a PNG")
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        bad=rows()[first.source_id]
        assert bad.standing.status=="UNAVAILABLE" and bad.standing.png is None
        assert bad.guild_header.status=="PNG_READY" and len(bad.roster)==1
    finally:
        s.close()

def test_qt_preview_and_placeholder(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.frontend.app.hero_image_preview import HeroStage,standing_label
    from dd_viewer.shared.models.hero_images import HeroImage
    app=QApplication.instance() or QApplication([])
    asset=HeroImage("STANDING","PNG_READY",dimensions=(1,1),png=png(b"\x01\x02\x03"))
    broken=HeroImage("STANDING","PNG_READY",dimensions=(1,1),png=b"invalid")
    assert standing_label(asset,"None").property("pictureReady")
    for label in (standing_label(asset,"None",stale=True),standing_label(broken,"None"),standing_label(None,"None")):
        assert not label.property("pictureReady") and not label.pixmap().isNull() and label.toolTip()=="None"
    header=HeroImage("GUILD_HEADER","PNG_READY",dimensions=(1,1),png=png(b"\xff\x00\x00"))
    for stage in (HeroStage(asset,header,"None"),HeroStage(None,None,"None")):
        stage.resize(400,stage.HEIGHT)
        plain=stage.grab().toImage()
        stage.set_background(True)
        assert stage.grab().toImage()!=plain
