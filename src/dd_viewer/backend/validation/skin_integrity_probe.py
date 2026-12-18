"""Candidate A14 read-only source probe. Not wired to P02 or staging.

Reuse S01 conservative checked reads; supplied scope must come from trusted
registration. No Windows handle/race certification, no Workspace checks.
"""
import hashlib
from dd_viewer.backend.io_readonly import checked_path,read_scope,UnsafePath
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.source_scope import SourceScope
from dd_viewer.shared.models.skin_integrity import IntegrityTarget,ResourceProbe,require_integrity_request

MAX_PROBE_BYTES=16*1024*1024 # provisional single-file bound

def probe_skin_resource(request,target,scope):
    require_integrity_request(request)
    if not isinstance(target,IntegrityTarget) or target not in request.targets:
        raise ValueError("exact requested target required")
    if not isinstance(scope,SourceScope) or scope.ref!=target.source or scope.root_identity is None:
        return ResourceProbe(request,target,"SOURCE_UNAVAILABLE")
    def root_matches():
        st=checked_path(scope.root,directory=True).lstat()
        return (st.st_dev,st.st_ino)==scope.root_identity
    # Separate unavailable registered root from a missing file observation.
    try:
        if not root_matches():return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
    except FileNotFoundError:return ResourceProbe(request,target,"SOURCE_UNAVAILABLE")
    except PermissionError:return ResourceProbe(request,target,"INACCESSIBLE")
    except UnsafePath:return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
    except (OSError,ValueError):return ResourceProbe(request,target,"READ_LIMIT_OR_ERROR")
    try:
        data=read_scope(scope,target.file,max_bytes=MAX_PROBE_BYTES)
        if not root_matches():return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
    except FileNotFoundError:
        # Missing source root is not evidence of a missing required file.
        try:
            if not root_matches():return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
        except FileNotFoundError:return ResourceProbe(request,target,"SOURCE_UNAVAILABLE")
        except PermissionError:return ResourceProbe(request,target,"INACCESSIBLE")
        except UnsafePath:return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
        except (OSError,ValueError):return ResourceProbe(request,target,"READ_LIMIT_OR_ERROR")
        return ResourceProbe(request,target,"MISSING_AT_PROBE")
    except PermissionError:return ResourceProbe(request,target,"INACCESSIBLE")
    except UnsafePath:return ResourceProbe(request,target,"UNSAFE_OR_CHANGED")
    except (OSError,ValueError):return ResourceProbe(request,target,"READ_LIMIT_OR_ERROR")
    return ResourceProbe(request,target,"READ_CHECKED",Fingerprint(hashlib.sha256(data).hexdigest()))
