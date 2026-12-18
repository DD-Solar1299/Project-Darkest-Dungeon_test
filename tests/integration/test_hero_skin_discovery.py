"""Actual read-session discovery of synthetic skin paths, no native runtime claims."""
from dataclasses import replace
from struct import pack
import zlib
import pytest
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R,SOURCE_TYPES
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType

def png():
    def chunk(k,d):return pack(">I",len(d))+k+d+pack(">I",zlib.crc32(k+d)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x01\x02\x03"))+chunk(b"IEND",b"")

def test_skin_discovery_exact_source_candidates_and_refresh(tmp_path):
    s=create_read_session()
    try:
        def run(c):return s.execute(c,lambda:False)
        def register(name,hero=True,refresh=True):
            root=tmp_path/name
            folder=root/"heroes"/"alpha"
            folder.mkdir(parents=True)
            if hero:(folder/"alpha.info.darkest").write_text("id_index: .index 0",encoding="utf-8")
            for leaf in ("alpha_B","custom_B","alpha_A") if hero else ("custom_B",):
                skin=folder/leaf
                skin.mkdir()
                (skin/"alpha_portrait_roster.png").write_bytes(png())
                if leaf=="alpha_A":
                    for label,version,atlas in (("valid","2.1.27","raw.png\nsize: 1,1\nformat: RGBA8888\n"),
                        ("mismatch","2.1.27","raw.png\nsize: 2,1\nformat: RGBA8888\n"),
                        ("missing","2.1.27","texture.png\nsize: 1,1\nformat: RGBA8888\n"),
                        ("old","2.1.25",None)):
                        (skin/(label+".skel")).write_bytes(b"\x00\x07"+version.encode())
                        if atlas is not None:(skin/(label+".atlas")).write_text(atlas,encoding="utf-8")
                    (skin/"raw.png").write_bytes(png())
            (folder/"anim").mkdir()
            (folder/"anim"/"texture.png").write_bytes(png())
            (root/"heroes"/"alphabet"/"alphabet_B").mkdir(parents=True)
            (root/"heroes"/"alphabet"/"alphabet_B"/"other.png").write_bytes(png())
            p=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data
            src=run(ReadCommand(R.REGISTER,token=p.token,confirmed=True)).data.refresh_ref
            if refresh:assert run(ReadCommand(R.REFRESH,source_id=src.source_id,source_revision=src.source_revision,confirmed=True)).status is ResultStatus.OK
            return src,folder
        first,folder=register("one")
        second,_=register("two",hero=False)
        # Unscanned source with a valid class definition remains separately unavailable.
        third,_=register("three",refresh=False)
        def page():return run(ReadCommand(R.VIEW_LIST,query=Query("hero_list","english",page_request=PageRequest(24)),source_types=SOURCE_TYPES)).data
        p=page()
        hero=next(x.record_ref for x in p.items if x.record_ref and x.record_ref.source_id==first.source_id)
        command=ReadCommand(R.HERO_SKINS,record_ref=hero,expected_index_revision=p.index_revision,source_types=SOURCE_TYPES)
        result=run(command)
        assert result.status is ResultStatus.PARTIAL
        report=result.data
        assert report.hero_ref==hero and report.index_revision==p.index_revision
        assert report.coverage=="PARTIAL_INVENTORY"
        assert len(report.candidates)==4 and len({c.candidate_id for c in report.candidates})==4
        assert all(c.target_hero==hero and c.classification=="UNKNOWN" and not c.merge_allowed for c in report.candidates)
        assert all("alphabet" not in c.relative_folder for c in report.candidates)
        by_source={row.source.source_id:row for row in report.sources}
        assert by_source[third.source_id].inventory_status=="SOURCE_NOT_CURRENT" and not by_source[third.source_id].complete
        assert len(by_source[first.source_id].shared_resources)==1
        assert all(c.association=="EXACT_HERO_CONTEXT" for c in by_source[first.source_id].candidates)
        assert by_source[second.source_id].candidates[0].association=="HERO_ID_PATH_CANDIDATE"
        assert by_source[second.source_id].candidates[0].effective_files_status=="UNVERIFIED_MANIFEST_OR_RULES"
        assert report.default_skin_id=="alpha_A"
        from uuid import uuid4
        a=next(c for c in report.candidates if c.observed_default)
        other=by_source[second.source_id].candidates[0]
        def preview_command(candidate,file):
            return ReadCommand(R.HERO_SKIN_IMAGE,record_ref=hero,expected_index_revision=p.index_revision,
                source_types=(candidate.source.source_type,),skin_source_id=candidate.source.source_id,
                skin_candidate_id=candidate.candidate_id,skin_image_file=file)
        request=preview_command(a,a.portrait_ref)
        viewed=run(request)
        assert viewed.status is ResultStatus.PARTIAL and viewed.data.image.png==png()
        assert viewed.data.status=="PNG_READY" and viewed.data.preview_kind=="ORIGINAL_CANDIDATE"
        assert run(preview_command(other,other.portrait_ref)).data.image.png==png()
        def spine(label):
            file=next(r.ref for r in a.files if r.ref.path.endswith("/"+label+".skel"))
            value=run(preview_command(a,file)).data
            assert value.spine is not None and value.image is None and value.runtime_status=="BLOCKED_A03"
            assert not value.spine.playback_verified
            return value.spine
        good=spine("valid")
        assert good.version=="2.1.27" and good.status=="METADATA_READY" and good.textures[0].status=="SIZE_MATCH"
        mismatch=spine("mismatch")
        assert mismatch.status=="INCOMPLETE" and mismatch.textures[0].declared_size==(2,1)
        assert mismatch.textures[0].actual_size==(1,1) and mismatch.textures[0].status=="SIZE_MISMATCH"
        assert spine("missing").textures[0].status=="NOT_OBSERVED"
        assert spine("old").status=="UNSUPPORTED_VERSION" and spine("old").version=="2.1.25"
        assert run(replace(request,skin_candidate_id=uuid4())).status is ResultStatus.ERROR
        assert run(replace(request,skin_image_file=by_source[first.source_id].shared_resources[0].ref)).status is ResultStatus.ERROR
        assert s.execute(request,lambda:True).status is ResultStatus.CANCELLED
        path=folder/"alpha_A"/"alpha_portrait_roster.png"
        original=path.read_bytes()
        path.write_bytes(original+b"changed")
        stale=run(request)
        assert stale.data.status=="STALE" and stale.data.image.png is None
        path.write_bytes(original)
        detail=run(ReadCommand(R.HERO_DETAIL,record_ref=hero,expected_index_revision=p.index_revision,hero_language="english",source_types=(hero.source,))).data
        assert detail.images.default_skin_id==report.default_skin_id
        assert sum(c.observed_default for c in report.candidates)==1
        scoped=run(replace(command,skin_source_id=second.source_id)).data
        assert len(scoped.sources)==1 and scoped.candidates==by_source[second.source_id].candidates
        assert run(replace(command,source_types=(SourceType.BASE_GAME,),skin_source_id=second.source_id)).status is ResultStatus.ERROR
        assert run(command).data==report and s.execute(command,lambda:True).status is ResultStatus.CANCELLED
        before=(folder/"alpha_A"/"alpha_portrait_roster.png").read_bytes()
        assert before==png()
        assert run(ReadCommand(R.REFRESH,source_id=first.source_id,source_revision=first.source_revision,confirmed=True)).status is ResultStatus.OK
        assert run(command).status is ResultStatus.ERROR
        assert run(request).status is ResultStatus.ERROR
        p=page()
        fresh=next(x.record_ref for x in p.items if x.record_ref and x.record_ref.source_id==first.source_id)
        after=run(replace(command,record_ref=fresh,expected_index_revision=p.index_revision)).data
        assert {c.candidate_id for c in after.candidates}=={c.candidate_id for c in report.candidates}
        assert (folder/"alpha_A"/"alpha_portrait_roster.png").read_bytes()==before
        with pytest.raises(ValueError):replace(command,confirmed=True)
        with pytest.raises(ValueError):replace(command,source_types=())
    finally:s.close()
