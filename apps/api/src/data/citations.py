from src.data.loader import load_shared
from src.shared.citation import SourceCitation

_EXPLORE = load_shared("explore-citations.json")
CYCLE = str(_EXPLORE["cycleYear"])
VERIFIED = str(_EXPLORE["lastVerified"])
_CITATIONS = _EXPLORE["citations"]


def cite(source_name: str, url: str, snippet: str) -> SourceCitation:
    return SourceCitation(
        sourceName=source_name,
        sourceUrl=url,
        cycleYear=CYCLE,
        lastVerified=VERIFIED,
        snippet=snippet,
    )


def _citation(name: str) -> SourceCitation:
    return SourceCitation.model_validate(_CITATIONS[name])


UC_APPLY = _citation("UC_APPLY")
UC_TRANSFER = _citation("UC_TRANSFER")
CAL_GETC = _citation("CAL_GETC")
TAG = _citation("TAG")
ASSIST = _citation("ASSIST")
F1 = _citation("F1")
BERKELEY = _citation("BERKELEY")
UCLA = _citation("UCLA")
UCSD = _citation("UCSD")
UCDAVIS = _citation("UCDAVIS")
STANFORD = _citation("STANFORD")
MIT = _citation("MIT")
CMU = _citation("CMU")
NYU = _citation("NYU")
UMICH = _citation("UMICH")
DEANZA = _citation("DEANZA")
SMC = _citation("SMC")
DVC = _citation("DVC")
