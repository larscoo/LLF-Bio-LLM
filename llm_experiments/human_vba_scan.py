"""Read-only decompression for public-template source blinding inspection.

MS-OVBA 2.4.1.3.1 and 2.4.1.3.19.1. This never changes or executes VBA and
does not replace the accepted full-stream integrity comparison.
"""
import hashlib
import re
from .vba_integrity import Compound


def decompress(data):
    if not data or data[0]!=1:raise ValueError('Not a compressed VBA container')
    out=bytearray();pos=1
    while pos<len(data):
        start=pos
        if pos+2>len(data):raise ValueError('Truncated VBA chunk')
        header=int.from_bytes(data[pos:pos+2],'little');pos+=2
        end=start+(header&4095)+3
        if (header>>12)&7!=3 or end>len(data):raise ValueError('Invalid VBA chunk')
        chunk_start=len(out)
        if not header&32768:
            if end-pos!=4096:raise ValueError('Invalid raw VBA chunk')
            out.extend(data[pos:end]);pos=end
        else:
            while pos<end:
                flags=data[pos];pos+=1
                for bit in range(8):
                    if pos>=end:break
                    if flags&(1<<bit):
                        if pos+2>end:raise ValueError('Truncated VBA copy token')
                        token=int.from_bytes(data[pos:pos+2],'little');pos+=2
                        difference=len(out)-chunk_start
                        bits=max(4,(difference-1).bit_length())
                        mask=65535>>bits;length=(token&mask)+3;offset=(token>>(16-bits))+1
                        if offset>difference:raise ValueError('Invalid VBA copy offset')
                        for _ in range(length):out.append(out[-offset])
                    else:out.append(data[pos]);pos+=1
                    if len(out)-chunk_start>4096:raise ValueError('VBA chunk bound exceeded')
        if len(out)>1024*1024:raise ValueError('VBA source inspection bound exceeded')
    return bytes(out)


def sources(binary):
    compound=Compound(binary);result={}
    for path,data in compound.streams.items():
        if not path.startswith('VBA/') or path in ('VBA/dir','VBA/_VBA_PROJECT') or path.startswith('VBA/__SRP_'):continue
        matches=[]
        for offset,b in enumerate(data):
            if b!=1 or offset+3>=len(data) or ((int.from_bytes(data[offset+1:offset+3],'little')>>12)&7)!=3:continue
            try:text=decompress(data[offset:])
            except ValueError:continue
            if text.startswith(b'Attribute VB_Name = "') and re.match(rb'Attribute VB_Name = "'+re.escape(path[4:].encode())+rb'"',text):
                matches.append(text)
        if len(matches)!=1:raise ValueError('Cannot uniquely inspect accepted VBA module source')
        result[path]=matches[0]
    if len(result)!=8:raise ValueError('Unexpected accepted VBA module inventory')
    return result


def scan(binary, forbidden):
    source=sources(binary)
    content='\n'.join(b.decode('cp1252') for b in source.values()).casefold()
    if any(s.casefold() in content for s in forbidden if s):raise ValueError('Prohibited information found in compressed VBA source')
    return {'modules_inspected':len(source),'source_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in source.items()},
            'prohibited_tokens_found':False,'vba_executed_or_modified':False}
