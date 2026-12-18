"""Synthetic data foundation smoke in isolated installed wheel. No real game paths."""
from pathlib import Path
import hashlib
import sys
import tempfile
from dataclasses import replace

from dd_viewer.backend.settings.registration import RegistrationRepository, encode_registration
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint, decode_checkpoint
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.search import SearchService
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.contracts.query import Query, PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
import dd_viewer.backend.settings.registration as registration_module
import dd_viewer.backend.index.search as search_module


class Storage:
    def __init__(self):
        self.data = encode_registration(RegistrationSnapshot(0,()))

    def load(self):
        return self.data

    def compare_and_swap(self, expected, updated):
        if self.data.fingerprint != expected:
            raise ValueError("stale storage")
        self.data = updated


def smoke():
    assert Path(registration_module.__file__).is_relative_to(Path(sys.prefix))
    assert Path(search_module.__file__).is_relative_to(Path(sys.prefix))
    with tempfile.TemporaryDirectory(prefix="dd-synthetic-") as temp:
        root = Path(temp)/"source"
        (root/"effects").mkdir(parents=True)
        (root/"localization").mkdir()
        effect = root/"effects/a.effects.darkest"
        effect.write_bytes(b'effect: .name "test_a" .buff_ids "sharp"\neffect: .name "test_b"')
        loc = root/"localization/a.string_table.xml"
        loc.write_bytes('<root><language id="koreana"><entry id="dialog">시험 번역</entry></language></root>'.encode("utf-8"))
        original = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (effect,loc)}
        storage = Storage()
        source = SourceService(RegistrationRepository(storage))
        scope,_ = source.apply_selected(source.preview(root,SourceType.USER_CUSTOM),confirmed=True)
        assert RegistrationRepository(storage).snapshot().scopes == (scope,)
        store = IndexStore()
        index = IndexService(ScannerService(),ParserService(),store)
        try:
            assert index.refresh(scope,expected_revision=0,generation=0)[1]
            search = SearchService(index)
            ids = (scope.ref.source_id,)
            q = Query("GLOBAL","koreana",text="test",page_request=PageRequest(1))
            first = search.search(q,allowed_sources=ids)
            assert first.status is ResultStatus.OK and first.data.total == 2
            second = search.search(replace(q,page_request=PageRequest(1,first.data.next_cursor)),allowed_sources=ids)
            assert second.data.items[0].record_ref.data_id == "test_b"
            translation = search.search(Query("TRANSLATION","koreana",text="시험"),allowed_sources=ids)
            assert translation.status is ResultStatus.OK and translation.data.items[0].translation_entry.text == "시험 번역"
            assert index.refresh(scope,expected_revision=0,generation=1)[1]
            record = store.resolve("effect","test_a",scope.ref.source_id).exact_ref
            raw,fp = encode_checkpoint(store.identity_checkpoint())
            checkpoint = decode_checkpoint(raw,expected_fingerprint=fp)
        finally:
            store.close()
        restored = IndexStore(checkpoint=checkpoint)
        try:
            index = IndexService(ScannerService(),ParserService(),restored)
            assert index.refresh(scope,expected_revision=0,generation=0)[1]
            assert restored.resolve("effect","test_a",scope.ref.source_id).exact_ref == record
        finally:
            restored.close()
        assert original == {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in original}
    print("Installed wheel synthetic registration/search/rebuild E2E PASS")


if __name__ == "__main__":
    smoke()
