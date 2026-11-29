"""Read the owner's packed GLB and rebuild its buffer with the original motion bytes."""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets/models/characters'
OUT = ASSETS / 'market_cast'
REVIEW = ROOT / 'local/review/market-cast'
TYPES = {5126:'<f4', 5123:'<u2', 5121:'u1', 5125:'<u4'}
WIDTH = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

class GLB:
    def __init__(self, path):
        data = path.read_bytes()
        length = struct.unpack_from('<I', data, 12)[0]
        self.doc = json.loads(data[20:20+length])
        binary = data[28+length:]
        self.views = [binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
                      for v in self.doc['bufferViews']]

    def array(self, i):
        a = self.doc['accessors'][i]
        return np.frombuffer(self.views[a['bufferView']], TYPES[a['componentType']]).reshape(-1, WIDTH[a['type']])

    def replace(self, i, values):
        a = self.doc['accessors'][i]
        arr = np.asarray(values, dtype=TYPES[a['componentType']]).reshape(-1,WIDTH[a['type']])
        self.views[a['bufferView']] = arr.tobytes()
        a['count'] = len(arr)
        if 'min' in a:
            a.update(min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist())

    def write(self, path):
        binary = bytearray()
        for view, block in zip(self.doc['bufferViews'],self.views):
            view.update(byteOffset=len(binary), byteLength=len(block))
            binary.extend(block)
            binary.extend(bytes(-len(binary)%4))
        self.doc['buffers'][0]['byteLength'] = len(binary)
        header = json.dumps(self.doc,separators=(',',':')).encode()
        header += b' ' * (-len(header)%4)
        path.write_bytes(struct.pack('<4sIIII', b'glTF',2,28+len(header)+len(binary),len(header),0x4e4f534a)
                         +header+struct.pack('<II',len(binary),0x004e4942)+binary)

def donor():
    path = ASSETS/'original/jamie_lod0.glb'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == '50ca98022a37bbaec6df7b6fb62836740628f5e4daf9eadd60f00b67f17f716f'
    return GLB(path)
