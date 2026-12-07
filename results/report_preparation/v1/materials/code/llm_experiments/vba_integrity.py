"""Narrow, read-only VBA equivalence for the observed native Excel save.

All logical streams (including source and compiled/performance caches) must be
byte-identical, except PROJECT's GUID and equivalently decoded CMG/DPB/GC.
Only physical CFB allocation/tree ordering and storage timestamps may vary.
Unknown structures fail closed; no VBA is executed or rewritten.

Specifications: MS-CFB 2.6; MS-OVBA 2.3.1 and 2.4.3.3.
"""
import hashlib
import math
import re
import struct

FREE, END, FAT = 0xffffffff, 0xfffffffe, 0xfffffffd


def _require(value, message):
    if not value:
        raise ValueError(message)


def _u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


class Compound:
    """Bounded CFB v3 reader; no external dependencies or speculative recovery."""
    def __init__(self, data):
        _require(512 <= len(data) <= 16*1024*1024 and len(data) % 512 == 0, 'Unsupported CFB size')
        _require(data[:8] == bytes.fromhex('d0cf11e0a1b11ae1'), 'Invalid CFB signature')
        _require(data[8:24] == bytes(16) and data[26:34] == bytes.fromhex('0300feff09000600'), 'Unsupported CFB format')
        _require(_u32(data, 40) == 0 and _u32(data, 56) == 4096 and _u32(data, 72) == 0 and _u32(data, 68) == END, 'Unsupported CFB allocation format')
        self.data, self.sectors = data, len(data)//512-1
        fat_ids = list(struct.unpack_from('<109I', data, 76))
        count = _u32(data, 44)
        _require(0 < count <= 109 and all(n == FREE for n in fat_ids[count:]), 'Invalid CFB FAT inventory')
        fat_ids = fat_ids[:count]
        _require(len(set(fat_ids)) == count and all(n < self.sectors for n in fat_ids), 'Invalid FAT sectors')
        self.used = set(fat_ids)
        self.mini_used = set()
        self.fat = [v for n in fat_ids for v in struct.unpack('<128I', self.sector(n))]
        _require(all(self.fat[n] == FAT for n in fat_ids), 'FAT sector marker mismatch')
        directory = self.chain(_u32(data, 48), self.fat)
        _require(0 < len(directory) <= 512*128, 'Unsupported directory size')
        self.entries = []
        for offset in range(0, len(directory), 128):
            d = directory[offset:offset+128]
            kind = d[66]
            _require(kind in (0, 1, 2, 5), 'Unsupported directory object')
            if not kind:
                self.entries.append(None)
                continue
            size = struct.unpack_from('<H', d, 64)[0]
            _require(2 <= size <= 64 and size % 2 == 0 and d[size-2:size] == b'\0\0', 'Invalid CFB name')
            name = d[:size-2].decode('utf-16le')
            _require(name and not any(c in name for c in '\0/\\'), 'Invalid CFB object name')
            self.entries.append({'name': name, 'kind': kind, 'left': _u32(d,68), 'right': _u32(d,72),
                                 'child': _u32(d,76), 'clsid': d[80:96].hex(), 'state': _u32(d,96),
                                 'creation': d[100:108].hex(), 'modified': d[108:116].hex(),
                                 'start': _u32(d,116), 'size': struct.unpack_from('<Q',d,120)[0]})
        root = self.entries[0]
        _require(root and root['kind'] == 5 and root['name'] == 'Root Entry' and root['left'] == root['right'] == FREE, 'Invalid CFB root')
        _require(root['creation'] == '00'*8, 'Invalid root creation timestamp')
        self.mini = self.sized_chain(root['start'], self.fat, root['size'])
        raw_mfat = self.chain(_u32(data,60), self.fat)
        _require(len(raw_mfat) == _u32(data,64)*512, 'Mini FAT length mismatch')
        self.mfat = list(struct.unpack('<'+str(len(raw_mfat)//4)+'I', raw_mfat))
        self.streams = {}
        self.metadata = {'/': {k:root[k] for k in ('kind','clsid','state')}}
        self.timestamps = {'/': (root['creation'],root['modified'])}
        seen = {0}
        names = set()
        def walk(number, parent, depth=0):
            if number == FREE:
                return
            _require(depth <= 64 and number < len(self.entries) and number not in seen, 'Cyclic or invalid directory')
            seen.add(number)
            d = self.entries[number]
            _require(d is not None and d['kind'] in (1,2), 'Invalid directory child')
            walk(d['left'],parent,depth+1)
            name = '/'.join((*parent,d['name']))
            _require(name.casefold() not in names, 'Ambiguous CFB name')
            names.add(name.casefold())
            self.metadata[name] = {k:d[k] for k in ('kind','clsid','state')}
            self.timestamps[name] = (d['creation'],d['modified'])
            if d['kind'] == 2:
                _require(d['child'] == FREE, 'Stream has directory children')
                small = d['size'] < 4096
                self.streams[name] = self.sized_chain(d['start'], self.mfat if small else self.fat, d['size'], small)
            else:
                walk(d['child'],(*parent,d['name']),depth+1)
            walk(d['right'],parent,depth+1)
        walk(root['child'],())
        _require(seen == {n for n,d in enumerate(self.entries) if d is not None}, 'Unreachable live CFB object')
        _require(all(n in self.used or self.fat[n] == FREE for n in range(self.sectors)), 'Unreferenced allocated CFB sector')

    def sector(self, number):
        _require(0 <= number < self.sectors, 'Sector outside CFB')
        return self.data[(number+1)*512:(number+2)*512]

    def chain(self, number, fat, mini=False):
        values = []
        seen = set()
        while number != END:
            _require(number < len(fat) and number not in seen, 'Invalid or cyclic CFB chain')
            seen.add(number)
            used = self.mini_used if mini else self.used
            _require(number not in used, 'Overlapping CFB chains')
            used.add(number)
            if mini:
                _require((number+1)*64 <= len(self.mini), 'Mini sector outside root pool')
                values.append(self.mini[number*64:(number+1)*64])
            else:
                values.append(self.sector(number))
            number = fat[number]
        return b''.join(values)

    def sized_chain(self, start, fat, size, mini=False):
        _require(size <= len(self.data), 'Oversized CFB stream')
        raw = self.chain(start,fat,mini)
        _require(len(raw) == math.ceil(size/(64 if mini else 512))*(64 if mini else 512), 'CFB stream length mismatch')
        return raw[:size]


def _decode(value, guid):
    _require(re.fullmatch(rb'[0-9A-Fa-f]{2,4096}',value) and len(value)%2 == 0, 'Invalid PROJECT protection encoding')
    data = bytes.fromhex(value.decode('ascii'))
    _require(len(data) >= 8, 'Truncated PROJECT protection encoding')
    seed, version, key = data[:3]
    _require(seed ^ version == 2 and seed ^ key == sum(guid)%256, 'PROJECT encoding key/version mismatch')
    plain, a, b, c = [], seed ^ key, key, version
    for encoded in data[3:]:
        decoded = encoded ^ ((c+a)&255)
        plain.append(decoded)
        a,b,c = decoded,encoded,b
    plain = bytes(plain[(seed&6)//2:])
    _require(len(plain) >= 4 and int.from_bytes(plain[:4],'little') == len(plain)-4, 'PROJECT decoded length mismatch')
    return plain[4:]


def project_semantics(raw):
    """Normalize only GUID and equivalent obfuscation; retain all other bytes."""
    guid = re.findall(rb'^ID="(\{[0-9A-Fa-f-]{36}\})"\r?$', raw, re.M)
    _require(len(guid) == 1 and re.fullmatch(rb'\{[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}',guid[0]), 'Invalid PROJECT GUID')
    normalized = re.sub(rb'^ID="[^"\r\n]+"', b'ID="<project-guid>"', raw, count=1, flags=re.M)
    decoded = {}
    for key in (b'CMG',b'DPB',b'GC'):
        pattern = rb'^'+key+rb'="([^"\r\n]*)"(?=\r?$)'
        values = re.findall(pattern,raw,re.M)
        _require(len(values)==1, 'Missing/duplicate PROJECT security field')
        decoded[key.decode()] = _decode(values[0],guid[0])
        replacement = key+b'="decoded:'+decoded[key.decode()].hex().encode()+b'"'
        normalized = re.sub(pattern,lambda _:replacement,normalized,flags=re.M)
    _require(len(decoded['CMG'])==4 and len(decoded['GC'])==1, 'Invalid PROJECT security state length')
    return normalized, {k:hashlib.sha256(v).hexdigest() for k,v in decoded.items()}


def compare(issued, submitted):
    """Reject source, compiled-cache, security-state and other metadata changes."""
    a,b = Compound(issued),Compound(submitted)
    _require(a.metadata == b.metadata and a.streams.keys() == b.streams.keys(), 'VBA object inventory/metadata changed')
    _require('PROJECT' in a.streams, 'VBA PROJECT stream absent')
    equal = []
    for name in a.streams:
        if name == 'PROJECT':
            _require(project_semantics(a.streams[name]) == project_semantics(b.streams[name]), 'VBA PROJECT/security semantics changed')
        else:
            _require(a.streams[name] == b.streams[name], 'VBA source/compiled/cache stream changed: '+name)
            equal.append(name)
    return {'policy_version':'1.0','binary_identical':issued==submitted,
            'issued_sha256':hashlib.sha256(issued).hexdigest(), 'submitted_sha256':hashlib.sha256(submitted).hexdigest(),
            'logical_streams':len(a.streams),'byte_identical_non_project_streams':len(equal),
            'all_source_and_compiled_streams_identical':True,'project_security_semantics_identical':True,
            'storage_timestamps_changed':a.timestamps!=b.timestamps,
            'allowed_differences':['CFB allocation and directory ordering','storage timestamps','PROJECT GUID and equivalent CMG/DPB/GC obfuscation'],
            'source_only_or_recompiled_cache_exceptions_allowed':False}
