"""User-provided REQ-HERO-BUILD-001 recommendation table, not official data."""
from dd_viewer.shared.models.identity import SourceType

ROWS={
"crusader":("전열 딜러, 탱커","스트레스 힐, 서브 힐","1~2열 (지원 시 3~4열)"),
"highwayman":("유동 딜러 (반격)","진형 이동","1~3열"),
"plague_doctor":("후열 기절, 중독 딜러","서브 힐, 중독·출혈 해제","3~4열"),
"vestal":("메인 힐러 (광역·단일)","후열 기절","3~4열"),
"houndmaster":("표식·출혈 딜러","광역 스트레스 힐, 회피 탱커","2~4열"),
"bounty_hunter":("표식 딜러","기절, 적 진형 붕괴","1~3열"),
"occultist":("메인 힐러 (단일)","표식, 전열 기절","3~4열 (기절 시 1~2열)"),
"jester":("스트레스 힐러, 버퍼","출혈 딜러, 마무리 일격","3열"),
"leper":("전열 폭딜러","자가 탱킹","1열"),
"man_at_arms":("정통 탱커 (아군 보호)","반격, 파티 버퍼","1~2열 (버프 시 4열)"),
"hellion":("전열 딜러 (전 열 타격)","전열 광역 기절","1열"),
"grave_robber":("치명타·방어 무시 딜러","진형 이동","2~4열"),
"arbalest":("후열 표식 딜러","서브 힐, 은신 해제","4열"),
"abomination":("기절 서포터 / 변신 딜러","자가 힐 및 스트레스 관리","2~3열"),
"antiquarian":("재화 파밍 서포터","아군 회피 버프, 서브 힐","3~4열"),
}
# Original approved rows retained but not bound without actual ID/path evidence.
UNBOUND_ROWS=(("고행자 (DLC)","출혈 딜러, 특수 힐러","스트레스 전이","1~2열"),
("방패 파괴자 (DLC)","방어 무시·유동 딜러","진형 붕괴, 중독","1~3열"))

def recommendation(ref):
    return ROWS.get(ref.data_id) if ref.source is SourceType.BASE_GAME else None
