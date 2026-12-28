"""Offline receipt-mark guard prototype. No model or document acceptance authority."""
import json

ALLOWED = frozenset(('present','absent','unclear'))
MAX_RESPONSE_CHARS = 4096

def _unique_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ValueError('duplicate key')
        obj[key]=value
    return obj

def _reject_constant(value):
    raise ValueError('non-JSON constant')

def guard(raw):
    """Validate original model response without repairing, coercing, or accepting it."""
    invalid=dict(schema_valid=False,observed_mark=None,route='SEND_FOR_REVIEW',reason='SCHEMA_INVALID')
    if not isinstance(raw,str) or len(raw)>MAX_RESPONSE_CHARS:
        return invalid
    try:
        value=json.loads(raw,object_pairs_hook=_unique_object,parse_constant=_reject_constant)
    except (ValueError,RecursionError):
        return invalid
    if isinstance(value,str) and value in ALLOWED:
        return {**invalid,'observed_mark':value}
    if not isinstance(value,dict) or set(value)!={'mark'}:
        return invalid
    mark=value['mark']
    if not isinstance(mark,str) or mark not in ALLOWED:
        return invalid
    reason={'present':'MARK_ONLY_NOT_DOCUMENT_ACCEPTANCE','absent':'ABSENCE_NOT_VERIFIED','unclear':'AMBIGUOUS_MARK'}[mark]
    return dict(schema_valid=True,observed_mark=mark,route='CANDIDATE_PRESENT' if mark=='present' else 'SEND_FOR_REVIEW',reason=reason)
