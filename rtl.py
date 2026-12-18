"""Visual shaping of static labels on X11 Tk, which lacks Arabic shaping.
Logical text in editable fields and model input is not modified.
"""
import ctypes as c
import sys
try:
    _fn=c.CDLL('libfribidi.so.0').fribidi_log2vis if sys.platform.startswith('linux') else None
    if _fn:
        _fn.argtypes=[c.POINTER(c.c_uint32),c.c_int,c.POINTER(c.c_uint32),c.POINTER(c.c_uint32),c.c_void_p,c.c_void_p,c.c_void_p]
        _fn.restype=c.c_int
except OSError: _fn=None

def visual(text):
    if not _fn or not any('\u0600'<=x<='\u06ff' for x in text): return text
    src=(c.c_uint32*len(text))(*map(ord,text)); dest=(c.c_uint32*len(text))(); base=c.c_uint32(0x111)
    if not _fn(src,len(text),c.byref(base),dest,None,None,None):return text
    return ''.join(chr(x) for x in dest if x not in (0,0x200c,0x200d,0xfeff))
