"""Decode authentic receipts and publish only bounded, non-identifying examples."""
from collections import Counter
import json
import sys
from phase import PHASE,ROOT,write,sha

sys.path.insert(0,str(ROOT))
import msgpack
from server.dev_gateway.framing import FrameParser
from server.combat_gateway.pregame import client_values


def clean(v):
    if isinstance(v,msgpack.ExtType):return dict(extension=v.code,value=v.data.decode('ascii') if v.code==43 else '<reference>')
    if isinstance(v,bytes):return v.decode('ascii') if not v.startswith(b'4d5357') else '<retained-player>'
    if isinstance(v,dict):return {str(clean(k)):clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [clean(x) for x in v]
    return v


def derive():
    sessions=[];captures=[];results=[]
    for name in ['live4','input-final']:
        p=PHASE/'private/live'/name/'events.jsonl'
        rows=[json.loads(line) for line in p.read_text().splitlines()]
        counts=Counter()
        for r in rows:
            if r['event']=='combat_frame' and r['method_index']==7:
                frames=FrameParser().feed(bytes.fromhex(r['frame_hex']))
                assert len(frames)==1
                values=client_values(frames[0]);op=values[-1];counts[op]+=1
                if op in [124,489] or (op==1455 and values[2]==1):
                    captures.append(dict(session=name,elapsed_ms=r['elapsed_ms'],opcode=op,values=clean(values),
                                         frame_sha256=__import__('hashlib').sha256(bytes.fromhex(r['frame_hex'])).hexdigest()))
            if r['event']=='gameplay_request' and r.get('request',{}).get('opcode') in [124,489]:
                results.append(dict(session=name,request=r['request']))
        sessions.append(dict(name=name,path=p.relative_to(PHASE).as_posix(),sha256=sha(p),
                             opcode_counts=dict(sorted(counts.items()))))
    ui=['directional-slot1','directional-slot2','targeted-slot4','learn-slot1','learn-slot2','inputs-after']
    proofs={n:sha(PHASE/'private/session2/ui'/(n+'.png')) for n in ui}
    raw=PHASE/'private/session4/ranged-final.jsonl'
    packer=[json.loads(l) for l in raw.read_text().splitlines() if json.loads(l)['kind']=='packer_probe']
    assert packer and packer[0]['output']==[7,None]
    return dict(sessions=sessions,receipts=captures,server_results=results,not_emitted_ui_sha256=proofs,
        not_emitted=dict(skill_slots=['spl1','spl2','spl4'],actions=[4,5,7,8],
                        reason='Original online skill buttons remain locked after ignored opcode 124. Seven EQ-1 items have no active spell. These gestures emitted no 489 of the requested form.'),
        packer_probe=dict(raw_sha256=sha(raw),observation=packer[0]),
        identity_policy='Retained player reference redacted; unit 11 is a synthetic match unit, not a device/account identifier.')


if __name__=='__main__':
    from extract import encoded
    out=derive()
    if '--check' in sys.argv:assert (PHASE/'input_oracle.json').read_bytes()==encoded(out)
    else:(PHASE/'input_oracle.json').write_bytes(encoded(out))
    print(len(out['receipts']),'authentic bounded input receipts decoded')
