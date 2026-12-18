from dd_viewer.backend.normalization.hero_skill import rank
from dd_viewer.shared.models.parsed import Node,Field,Token

def test_documented_rank_syntax_and_unsupported_tokens():
    def obs(name,value):
        f=Field(name,() if value is None else (Token(value,value,1,1),),1,1)
        return rank(Node("combat_skill",(f,),1),name)
    assert obs("launch","43").ranks==(3,4)
    assert obs("target","@4321").faction=="ALLY"
    assert obs("target","~12").selection=="MULTIPLE"
    assert obs("target","?1234").selection=="RANDOM"
    assert obs("target","@~1234").status=="UNKNOWN_SYNTAX"
    assert obs("target","~@1234").status=="UNKNOWN_SYNTAX"
    assert obs("target",None).status=="EMPTY_UNVERIFIED"
    assert obs("launch","11").status=="UNKNOWN_SYNTAX"
    assert obs("target","5").ranks==()
    assert rank(Node("combat_skill",(),1),"target").status=="MISSING"
