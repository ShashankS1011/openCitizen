"""Sparse access to very large, static, indexed lobby meshes.

Build pages directly from the stock decoder once. Only use the mapped reader
after comparing it, triangle for triangle, with the decoded collision source.
"""

import json
import mmap
import struct

import numpy as np


class Pages:
    SIZE = 32

    def __init__(self, path, raw):
        self.path = path
        self.start = np.arange(0, len(raw), self.SIZE)
        pts = raw.reshape(-1, 3)
        self.lo = np.minimum.reduceat(pts, self.start*3)
        self.hi = np.maximum.reduceat(pts, self.start*3)
        self.size = len(raw)
        with path.open('rb') as stream:
            header = stream.read(20)
            n = struct.unpack_from('<I', header, 12)[0]
            self.doc = json.loads(stream.read(n))
            self.base = n+28
        # Change in transforms, encoding or primitive order must never
        # silently omit geometry. Check the entire selected export.
        for i in range(0, self.size, 65536):
            block = raw[i:i+65536]
            if not np.array_equal(self.read(np.arange(i, i+len(block))), block):
                raise ValueError(f'Mapped collision diverges from the stock decoder for {path}')

    def _field(self, buffer, i, width):
        accessor = self.doc['accessors'][i]
        view = self.doc['bufferViews'][accessor['bufferView']]
        kind = {5121:'u1', 5123:'<u2', 5125:'<u4', 5126:'<f4'}[accessor['componentType']]
        step = np.dtype(kind).itemsize
        return np.ndarray((accessor['count'], width), kind, buffer,
                          offset=self.base + view.get('byteOffset', 0) + accessor.get('byteOffset', 0),
                          strides=(view.get('byteStride', width*step), step))

    def _read(self, buf, ids):
        result = np.empty((len(ids),3,3), dtype='<f4')
        start = pos = 0
        for primitive in self.doc['meshes'][0]['primitives']:
            indices = self._field(buf, primitive['indices'], 1).reshape(-1,3)
            end = start + len(indices)
            j = np.searchsorted(ids, end)
            if j > pos:
                vertices = self._field(buf, primitive['attributes']['POSITION'], 3)
                result[pos:j] = vertices[indices[ids[pos:j] - start]][:,:, [0, 2, 1]]
            pos, start = j, end
        if pos != len(ids) or start != self.size:
            raise ValueError(f'Unexpected indexed triangle range for {self.path}')
        result[:,:,1] *= -1
        return result

    def read(self, ids):
        with self.path.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as buf:
            return self._read(buf, ids)

    def crop(self, windows):
        possible = np.zeros(len(self.start), bool)
        for region in windows:
            a,b = np.asarray(region).reshape(2,3)
            possible |= ((self.hi >= a) & (self.lo <= b)).all(axis=1)
        ids = (self.start[possible,None]+np.arange(self.SIZE)).ravel()
        ids = ids[ids < self.size]
        faces = self.read(ids)
        keep = np.zeros(len(ids), bool)
        low, high = faces.min(1), faces.max(1)
        for region in windows:
            a,b = np.asarray(region).reshape(2,3)
            keep |= ((high >= a) & (low <= b)).all(axis=1)
        return faces[keep]
