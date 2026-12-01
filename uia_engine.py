"""
uia_engine.py - High-speed, zero-dependency Windows UI Automation engine.
Designed for <50ms element lookup/invocation and smart UI stabilization.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Win32 / COM Constants & DLLs
# ---------------------------------------------------------------------------
ole32 = ctypes.OleDLL("ole32")
oleaut32 = ctypes.WinDLL("oleaut32")
user32 = ctypes.WinDLL("user32", use_last_error=True)

COINIT_MULTITHREADED = 0x0
COINIT_APARTMENTTHREADED = 0x2
RPC_E_CHANGED_MODE = -2147417850  # 0x80010106
CLSCTX_INPROC_SERVER = 0x1

VT_EMPTY = 0
VT_I4 = 3
VT_BSTR = 8

TreeScope_Element = 0x1
TreeScope_Children = 0x2
TreeScope_Descendants = 0x4
TreeScope_Subtree = TreeScope_Element | TreeScope_Descendants

PropertyConditionFlags_None = 0
PropertyConditionFlags_IgnoreCase = 1
PropertyConditionFlags_MatchSubstring = 2

# UIA Property IDs
UIA_BoundingRectanglePropertyId = 30001
UIA_ControlTypePropertyId = 30003
UIA_HasKeyboardFocusPropertyId = 30008
UIA_IsEnabledPropertyId = 30010
UIA_AutomationIdPropertyId = 30011
UIA_ClassNamePropertyId = 30012
UIA_NamePropertyId = 30005
UIA_IsOffscreenPropertyId = 30022
UIA_ValueValuePropertyId = 30045

# UIA Pattern IDs
UIA_InvokePatternId = 10000
UIA_ValuePatternId = 10002
UIA_ExpandCollapsePatternId = 10005
UIA_SelectionItemPatternId = 10010
UIA_TogglePatternId = 10015

# UIA ControlType IDs
CONTROL_TYPE_MAP: Dict[str, int] = {
    "button": 50000,
    "calendar": 50001,
    "checkbox": 50002,
    "combobox": 50003,
    "edit": 50004,
    "hyperlink": 50005,
    "image": 50006,
    "listitem": 50007,
    "list": 50008,
    "menu": 50009,
    "menubar": 50010,
    "menuitem": 50011,
    "progressbar": 50012,
    "radiobutton": 50013,
    "scrollbar": 50014,
    "slider": 50015,
    "spinner": 50016,
    "statusbar": 50017,
    "tab": 50018,
    "tabitem": 50019,
    "text": 50020,
    "toolbar": 50021,
    "tooltip": 50022,
    "tree": 50023,
    "treeitem": 50024,
    "custom": 50025,
    "group": 50026,
    "thumb": 50027,
    "datagrid": 50028,
    "dataitem": 50029,
    "document": 50030,
    "splitbutton": 50031,
    "window": 50032,
    "pane": 50033,
    "header": 50034,
    "headeritem": 50035,
    "table": 50036,
    "titlebar": 50037,
    "separator": 50038,
}
CONTROL_TYPE_NAMES: Dict[int, str] = {v: k for k, v in CONTROL_TYPE_MAP.items()}

# Win32 SendInput constants
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
VK_CONTROL = 0x11
VK_A = 0x41
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
SMTO_ABORTIFHUNG = 0x0002
WM_NULL = 0x0000


# ---------------------------------------------------------------------------
# COM Structures & GUIDs
# ---------------------------------------------------------------------------
class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, s: str) -> "GUID":
        s = s.strip("{}")
        parts = s.split("-")
        d1 = int(parts[0], 16)
        d2 = int(parts[1], 16)
        d3 = int(parts[2], 16)
        d4_bytes = bytes.fromhex(parts[3] + parts[4])
        return cls(d1, d2, d3, (ctypes.c_ubyte * 8)(*d4_bytes))


CLSID_CUIAutomation = GUID.from_str("{ff48dba4-60ef-4201-aa87-54103eef594e}")
IID_IUIAutomation = GUID.from_str("{30cbe57d-d9d0-452a-ab13-7ac5ac4825ee}")
IID_IUIAutomationInvokePattern = GUID.from_str("{fb377fbe-8ea6-46d5-9c73-6499642d3059}")
IID_IUIAutomationValuePattern = GUID.from_str("{a94cd8b1-0844-4cd6-9d2d-640537ab39e9}")
IID_IUIAutomationExpandCollapsePattern = GUID.from_str("{619be086-1f4e-4ee4-bafa-210128738730}")
IID_IUIAutomationSelectionItemPattern = GUID.from_str("{a8efa66a-0fda-421a-9194-3b021f3600ea}")
IID_IUIAutomationTogglePattern = GUID.from_str("{94cf8058-9b8d-4ab9-8bfd-4cd0a33c8c70}")


class _VARIANT_RECORD(ctypes.Structure):
    _fields_ = [("pvRecord", ctypes.c_void_p), ("pRecInfo", ctypes.c_void_p)]


class _VARIANT_UNION(ctypes.Union):
    _fields_ = [
        ("llVal", ctypes.c_longlong),
        ("lVal", ctypes.c_long),
        ("bstrVal", ctypes.c_void_p),
        ("boolVal", ctypes.c_short),
        ("_rec", _VARIANT_RECORD),
    ]


class VARIANT(ctypes.Structure):
    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("wReserved1", ctypes.c_ushort),
        ("wReserved2", ctypes.c_ushort),
        ("wReserved3", ctypes.c_ushort),
        ("u", _VARIANT_UNION),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUT_UNION)]


# Bind Win32/OLE signatures
ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
ole32.CoInitializeEx.restype = ctypes.c_long
ole32.CoCreateInstance.argtypes = [
    ctypes.POINTER(GUID),
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(GUID),
    ctypes.POINTER(ctypes.c_void_p),
]
ole32.CoCreateInstance.restype = ctypes.c_long

oleaut32.SysAllocString.argtypes = [ctypes.c_wchar_p]
oleaut32.SysAllocString.restype = ctypes.c_void_p
oleaut32.SysFreeString.argtypes = [ctypes.c_void_p]
oleaut32.SysFreeString.restype = None
oleaut32.VariantClear.argtypes = [ctypes.POINTER(VARIANT)]
oleaut32.VariantClear.restype = ctypes.c_long

user32.GetForegroundWindow.restype = wintypes.HWND
user32.IsWindow.argtypes = [wintypes.HWND]
user32.IsWindow.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.SendMessageTimeoutW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
]
user32.SendMessageTimeoutW.restype = wintypes.LPARAM
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT


# ---------------------------------------------------------------------------
# COM VTable & RAII Helpers
# ---------------------------------------------------------------------------
_PROTO_CACHE: Dict[Tuple[Any, ...], Any] = {}


def _vcall(ptr: int, slot: int, restype: Any, argtypes: Tuple[Any, ...], *args: Any) -> Any:
    if not ptr:
        raise RuntimeError("Attempted COM call on NULL pointer")
    key = (restype, argtypes)
    proto = _PROTO_CACHE.get(key)
    if proto is None:
        proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
        _PROTO_CACHE[key] = proto
    vtbl_addr = ctypes.c_void_p.from_address(ptr).value
    vtbl = ctypes.cast(vtbl_addr, ctypes.POINTER(ctypes.c_void_p))
    fn = proto(vtbl[slot])
    return fn(ptr, *args)


def _check_hr(hr: int, context: str) -> None:
    if hr < 0:
        raise OSError(f"COM call failed ({context}): HRESULT=0x{hr & 0xFFFFFFFF:08X}")


class ComPtr:
    """Lightweight RAII wrapper around raw COM interface pointers."""
    __slots__ = ("ptr",)

    def __init__(self, ptr: int = 0) -> None:
        self.ptr = int(ptr or 0)

    def __bool__(self) -> bool:
        return self.ptr != 0

    def __enter__(self) -> "ComPtr":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.release()

    def release(self) -> None:
        if self.ptr:
            p = self.ptr
            self.ptr = 0
            try:
                _vcall(p, 2, ctypes.c_ulong, ())  # IUnknown::Release
            except Exception:
                pass

    def __del__(self) -> None:
        self.release()


def _bstr_to_str(bstr_ptr: ctypes.c_void_p) -> str:
    if not bstr_ptr or not bstr_ptr.value:
        return ""
    try:
        return ctypes.wstring_at(bstr_ptr.value)
    finally:
        oleaut32.SysFreeString(ctypes.c_void_p(bstr_ptr.value))


def _variant_i4(val: int) -> VARIANT:
    v = VARIANT()
    v.vt = VT_I4
    v.u.lVal = int(val)
    return v


def _variant_bstr(val: str) -> Tuple[VARIANT, int]:
    b = oleaut32.SysAllocString(val)
    v = VARIANT()
    v.vt = VT_BSTR
    v.u.bstrVal = b
    return v, b


# ---------------------------------------------------------------------------
# Thread-Local UIA Client Singleton
# ---------------------------------------------------------------------------
_tls = threading.local()


def _get_uia() -> ComPtr:
    uia: Optional[ComPtr] = getattr(_tls, "uia", None)
    if uia is not None and uia.ptr:
        return uia

    hr = ole32.CoInitializeEx(None, COINIT_MULTITHREADED)
    if hr < 0 and hr != RPC_E_CHANGED_MODE:
        _check_hr(hr, "CoInitializeEx")

    raw = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(
        ctypes.byref(CLSID_CUIAutomation),
        None,
        CLSCTX_INPROC_SERVER,
        ctypes.byref(IID_IUIAutomation),
        ctypes.byref(raw),
    )
    _check_hr(hr, "CoCreateInstance(CUIAutomation)")
    uia = ComPtr(raw.value)
    _tls.uia = uia
    return uia


# ---------------------------------------------------------------------------
# Low-Level UIA Wrappers
# ---------------------------------------------------------------------------
def _create_standard_cache_request(uia: ComPtr, scope: int = TreeScope_Element) -> ComPtr:
    req_ptr = ctypes.c_void_p()
    # IUIAutomation::CreateCacheRequest = slot 20
    hr = _vcall(uia.ptr, 20, ctypes.c_long, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(req_ptr))
    _check_hr(hr, "CreateCacheRequest")
    req = ComPtr(req_ptr.value)

    for prop_id in (
        UIA_NamePropertyId,
        UIA_ControlTypePropertyId,
        UIA_AutomationIdPropertyId,
        UIA_ClassNamePropertyId,
        UIA_BoundingRectanglePropertyId,
        UIA_IsEnabledPropertyId,
        UIA_IsOffscreenPropertyId,
        UIA_HasKeyboardFocusPropertyId,
    ):
        # IUIAutomationCacheRequest::AddProperty = slot 3
        _vcall(req.ptr, 3, ctypes.c_long, (ctypes.c_int,), prop_id)

    # IUIAutomationCacheRequest::put_TreeScope = slot 7
    _vcall(req.ptr, 7, ctypes.c_long, (ctypes.c_int,), scope)
    return req


def _read_cached_element(el: ComPtr) -> Dict[str, Any]:
    """Reads pre-cached properties from an IUIAutomationElement in zero cross-process calls."""
    name_b = ctypes.c_void_p()
    auto_b = ctypes.c_void_p()
    cls_b = ctypes.c_void_p()
    ctype = ctypes.c_int(0)
    enabled = ctypes.c_long(0)
    offscreen = ctypes.c_long(0)
    focused = ctypes.c_long(0)
    rect = wintypes.RECT()

    # Cached getters (IUIAutomationElement slots 52..83)
    _vcall(el.ptr, 53, ctypes.c_long, (ctypes.POINTER(ctypes.c_int),), ctypes.byref(ctype))       # CachedControlType
    _vcall(el.ptr, 55, ctypes.c_long, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(name_b))  # CachedName
    _vcall(el.ptr, 58, ctypes.c_long, (ctypes.POINTER(ctypes.c_long),), ctypes.byref(focused))   # CachedHasKeyboardFocus
    _vcall(el.ptr, 60, ctypes.c_long, (ctypes.POINTER(ctypes.c_long),), ctypes.byref(enabled))   # CachedIsEnabled
    _vcall(el.ptr, 61, ctypes.c_long, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(auto_b))  # CachedAutomationId
    _vcall(el.ptr, 62, ctypes.c_long, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(cls_b))   # CachedClassName
    _vcall(el.ptr, 70, ctypes.c_long, (ctypes.POINTER(ctypes.c_long),), ctypes.byref(offscreen)) # CachedIsOffscreen
    _vcall(el.ptr, 75, ctypes.c_long, (ctypes.POINTER(wintypes.RECT),), ctypes.byref(rect))      # CachedBoundingRectangle

    w = max(0, rect.right - rect.left)
    h = max(0, rect.bottom - rect.top)
    return {
        "name": _bstr_to_str(name_b),
        "control_type": CONTROL_TYPE_NAMES.get(ctype.value, str(ctype.value)),
        "control_type_id": ctype.value,
        "automation_id": _bstr_to_str(auto_b),
        "class_name": _bstr_to_str(cls_b),
        "is_enabled": bool(enabled.value),
        "is_offscreen": bool(offscreen.value),
        "has_focus": bool(focused.value),
        "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom, "width": w, "height": h},
        "center": [rect.left + w // 2, rect.top + h // 2] if (w > 0 and h > 0) else None,
    }


def _get_target_root(uia: ComPtr, cache_req: ComPtr, window_hwnd: Optional[int], active_window_only: bool) -> ComPtr:
    el_ptr = ctypes.c_void_p()
    if window_hwnd:
        # ElementFromHandleBuildCache = slot 10
        hr = _vcall(
            uia.ptr, 10, ctypes.c_long,
            (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
            int(window_hwnd), cache_req.ptr, ctypes.byref(el_ptr),
        )
        _check_hr(hr, "ElementFromHandleBuildCache")
        return ComPtr(el_ptr.value)

    if active_window_only:
        fg = user32.GetForegroundWindow()
        if fg:
            hr = _vcall(
                uia.ptr, 10, ctypes.c_long,
                (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                int(fg), cache_req.ptr, ctypes.byref(el_ptr),
            )
            if hr >= 0 and el_ptr.value:
                return ComPtr(el_ptr.value)

    # GetRootElementBuildCache = slot 9
    hr = _vcall(
        uia.ptr, 9, ctypes.c_long,
        (ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
        cache_req.ptr, ctypes.byref(el_ptr),
    )
    _check_hr(hr, "GetRootElementBuildCache")
    return ComPtr(el_ptr.value)


def _get_control_walker(uia: ComPtr) -> ComPtr:
    w_ptr = ctypes.c_void_p()
    # get_ControlViewWalker = slot 14
    hr = _vcall(uia.ptr, 14, ctypes.c_long, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(w_ptr))
    _check_hr(hr, "get_ControlViewWalker")
    return ComPtr(w_ptr.value)


def _get_pattern(el: ComPtr, pattern_id: int, iid: GUID) -> Optional[ComPtr]:
    p_ptr = ctypes.c_void_p()
    # GetCurrentPatternAs = slot 14
    hr = _vcall(
        el.ptr, 14, ctypes.c_long,
        (ctypes.c_int, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)),
        pattern_id, ctypes.byref(iid), ctypes.byref(p_ptr),
    )
    if hr >= 0 and p_ptr.value:
        return ComPtr(p_ptr.value)
    return None


def _build_condition(
    uia: ComPtr,
    name: Optional[str],
    control_type: Optional[str],
    automation_id: Optional[str],
    match_mode: str,
) -> Optional[ComPtr]:
    """Builds an IUIAutomationCondition when native filtering is applicable."""
    conds: List[ComPtr] = []
    flags = PropertyConditionFlags_None if match_mode == "exact" else (
        PropertyConditionFlags_IgnoreCase | PropertyConditionFlags_MatchSubstring
    )

    if control_type:
        ct_id = CONTROL_TYPE_MAP.get(control_type.strip().lower())
        if ct_id is None and control_type.isdigit():
            ct_id = int(control_type)
        if ct_id is not None:
            v = _variant_i4(ct_id)
            c_ptr = ctypes.c_void_p()
            # CreatePropertyCondition = slot 23
            hr = _vcall(
                uia.ptr, 23, ctypes.c_long,
                (ctypes.c_int, VARIANT, ctypes.POINTER(ctypes.c_void_p)),
                UIA_ControlTypePropertyId, v, ctypes.byref(c_ptr),
            )
            if hr >= 0 and c_ptr.value:
                conds.append(ComPtr(c_ptr.value))

    if automation_id:
        v, b = _variant_bstr(automation_id)
        try:
            c_ptr = ctypes.c_void_p()
            slot = 23 if match_mode == "exact" else 24
            if slot == 24:
                hr = _vcall(
                    uia.ptr, 24, ctypes.c_long,
                    (ctypes.c_int, VARIANT, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)),
                    UIA_AutomationIdPropertyId, v, flags, ctypes.byref(c_ptr),
                )
            else:
                hr = _vcall(
                    uia.ptr, 23, ctypes.c_long,
                    (ctypes.c_int, VARIANT, ctypes.POINTER(ctypes.c_void_p)),
                    UIA_AutomationIdPropertyId, v, ctypes.byref(c_ptr),
                )
            if hr >= 0 and c_ptr.value:
                conds.append(ComPtr(c_ptr.value))
        finally:
            oleaut32.SysFreeString(b)

    if name and match_mode in ("exact", "contains"):
        v, b = _variant_bstr(name)
        try:
            c_ptr = ctypes.c_void_p()
            if match_mode == "contains":
                hr = _vcall(
                    uia.ptr, 24, ctypes.c_long,
                    (ctypes.c_int, VARIANT, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)),
                    UIA_NamePropertyId, v, flags, ctypes.byref(c_ptr),
                )
            else:
                hr = _vcall(
                    uia.ptr, 23, ctypes.c_long,
                    (ctypes.c_int, VARIANT, ctypes.POINTER(ctypes.c_void_p)),
                    UIA_NamePropertyId, v, ctypes.byref(c_ptr),
                )
            if hr >= 0 and c_ptr.value:
                conds.append(ComPtr(c_ptr.value))
        finally:
            oleaut32.SysFreeString(b)

    if not conds:
        return None
    while len(conds) > 1:
        c2 = conds.pop()
        c1 = conds.pop()
        and_ptr = ctypes.c_void_p()
        # CreateAndCondition = slot 25
        hr = _vcall(
            uia.ptr, 25, ctypes.c_long,
            (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
            c1.ptr, c2.ptr, ctypes.byref(and_ptr),
        )
        c1.release()
        c2.release()
        _check_hr(hr, "CreateAndCondition")
        conds.append(ComPtr(and_ptr.value))
    return conds[0]


# ---------------------------------------------------------------------------
# Win32 Physical Input Fallbacks
# ---------------------------------------------------------------------------
def _send_mouse_click(x: int, y: int, button: str = "left", double_click: bool = False) -> None:
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = max(1, user32.GetSystemMetrics(SM_CXVIRTUALSCREEN))
    vh = max(1, user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))

    nx = int(((x - vx) * 65535) / max(1, vw - 1))
    ny = int(((y - vy) * 65535) / max(1, vh - 1))

    down_flag = MOUSEEVENTF_RIGHTDOWN if button == "right" else MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_RIGHTUP if button == "right" else MOUSEEVENTF_LEFTUP

    def _mk_mouse(flags: int) -> INPUT:
        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.u.mi = MOUSEINPUT(nx, ny, 0, flags, 0, None)
        return inp

    seq = [
        _mk_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK),
        _mk_mouse(down_flag | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK),
        _mk_mouse(up_flag | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK),
    ]
    if double_click:
        seq.extend([
            _mk_mouse(down_flag | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK),
            _mk_mouse(up_flag | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK),
        ])

    arr = (INPUT * len(seq))(*seq)
    user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))


def _send_unicode_text(text: str, clear_first: bool = False) -> None:
    events: List[INPUT] = []

    def _add_vk(vk: int, up: bool = False) -> None:
        inp = INPUT()
        inp.type = INPUT_KEYBOARD
        inp.u.ki = KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP if up else 0, 0, None)
        events.append(inp)

    if clear_first:
        _add_vk(VK_CONTROL, False)
        _add_vk(VK_A, False)
        _add_vk(VK_A, True)
        _add_vk(VK_CONTROL, True)

    for ch in text:
        if ch == "\n":
            _add_vk(VK_RETURN, False)
            _add_vk(VK_RETURN, True)
            continue
        code = ord(ch)
        for up in (False, True):
            inp = INPUT()
            inp.type = INPUT_KEYBOARD
            inp.u.ki = KEYBDINPUT(0, code, KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0), 0, None)
            events.append(inp)

    if events:
        arr = (INPUT * len(events))(*events)
        user32.SendInput(len(events), arr, ctypes.sizeof(INPUT))


# ---------------------------------------------------------------------------
# Public API for Server & Agent
# ---------------------------------------------------------------------------
def _matches_filter(
    meta: Dict[str, Any],
    name: Optional[str],
    control_type: Optional[str],
    automation_id: Optional[str],
    match_mode: str,
) -> bool:
    if control_type and meta["control_type"] != control_type.strip().lower():
        if not (control_type.isdigit() and meta["control_type_id"] == int(control_type)):
            return False

    def _cmp(actual: str, expected: Optional[str]) -> bool:
        if expected is None:
            return True
        if match_mode == "exact":
            return actual == expected
        if match_mode == "regex":
            return bool(re.search(expected, actual, re.IGNORECASE))
        return expected.lower() in actual.lower()

    return _cmp(meta["name"], name) and _cmp(meta["automation_id"], automation_id)


def computer_uia_find_and_click(
    name: Optional[str] = None,
    control_type: Optional[str] = None,
    automation_id: Optional[str] = None,
    match_mode: str = "contains",
    window_hwnd: Optional[int] = None,
    active_window_only: bool = True,
    action: str = "click",
    click_fallback: bool = True,
    include_offscreen: bool = False,
    max_depth: int = 8,
    max_nodes: int = 450,
    set_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Finds a UI element by name, control_type, or automation_id and invokes/clicks it in <50ms.
    Actions: 'click' (Invoke/Toggle/Select pattern -> mouse fallback), 'double_click',
             'right_click', 'invoke', 'focus', 'set_text'.
    """
    t0 = time.perf_counter_ns()
    if not any([name, control_type, automation_id]):
        return {"ok": False, "error": "At least one of name, control_type, or automation_id is required."}

    uia = _get_uia()
    cache_req = _create_standard_cache_request(uia, TreeScope_Element)
    try:
        root = _get_target_root(uia, cache_req, window_hwnd, active_window_only)
    except Exception as exc:
        cache_req.release()
        return {"ok": False, "error": f"Failed to acquire target root: {exc}"}

    matched_el: Optional[ComPtr] = None
    matched_meta: Optional[Dict[str, Any]] = None
    strategy = "native_condition"

    try:
        cond = _build_condition(uia, name, control_type, automation_id, match_mode) if match_mode != "regex" else None
        if cond is not None:
            with cond:
                arr_ptr = ctypes.c_void_p()
                # FindAllBuildCache = slot 8
                hr = _vcall(
                    root.ptr, 8, ctypes.c_long,
                    (ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                    TreeScope_Subtree, cond.ptr, cache_req.ptr, ctypes.byref(arr_ptr),
                )
                if hr >= 0 and arr_ptr.value:
                    with ComPtr(arr_ptr.value) as arr:
                        length = ctypes.c_int(0)
                        _vcall(arr.ptr, 3, ctypes.c_long, (ctypes.POINTER(ctypes.c_int),), ctypes.byref(length))
                        for idx in range(min(length.value, 64)):
                            el_ptr = ctypes.c_void_p()
                            _vcall(arr.ptr, 4, ctypes.c_long, (ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)), idx, ctypes.byref(el_ptr))
                            if not el_ptr.value:
                                continue
                            candidate = ComPtr(el_ptr.value)
                            meta = _read_cached_element(candidate)
                            if (include_offscreen or not meta["is_offscreen"]) and _matches_filter(
                                meta, name, control_type, automation_id, match_mode
                            ):
                                matched_el = candidate
                                matched_meta = meta
                                break
                            candidate.release()

        # Bounded BFS fallback
        if matched_el is None:
            strategy = "bounded_bfs"
            with _get_control_walker(uia) as walker:
                queue: List[Tuple[ComPtr, int]] = [(root, 0)]
                visited = 0
                while queue and visited < max_nodes:
                    cur, depth = queue.pop(0)
                    visited += 1
                    meta = _read_cached_element(cur)
                    if (
                        depth > 0
                        and (include_offscreen or not meta["is_offscreen"])
                        and _matches_filter(meta, name, control_type, automation_id, match_mode)
                    ):
                        matched_el = cur
                        matched_meta = meta
                        break

                    if depth < max_depth:
                        child_ptr = ctypes.c_void_p()
                        _vcall(
                            walker.ptr, 10, ctypes.c_long,
                            (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                            cur.ptr, cache_req.ptr, ctypes.byref(child_ptr),
                        )
                        if cur is not root:
                            cur.release()
                        next_ptr_val = child_ptr.value
                        while next_ptr_val and visited + len(queue) < max_nodes:
                            child = ComPtr(next_ptr_val)
                            queue.append((child, depth + 1))
                            sib_ptr = ctypes.c_void_p()
                            _vcall(
                                walker.ptr, 12, ctypes.c_long,
                                (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                                child.ptr, cache_req.ptr, ctypes.byref(sib_ptr),
                            )
                            next_ptr_val = sib_ptr.value
                    else:
                        if cur is not root:
                            cur.release()

                for rem, _ in queue:
                    if rem is not root:
                        rem.release()

        if matched_el is None or matched_meta is None:
            return {
                "ok": False,
                "error": "Element not found",
                "query": {"name": name, "control_type": control_type, "automation_id": automation_id, "match_mode": match_mode},
                "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
            }

        # Execute requested action
        exec_method = "none"
        try:
            if set_text is not None or action == "set_text":
                text_val = "" if set_text is None else set_text
                vp = _get_pattern(matched_el, UIA_ValuePatternId, IID_IUIAutomationValuePattern)
                used_vp = False
                if vp is not None:
                    with vp:
                        ro = ctypes.c_long(0)
                        _vcall(vp.ptr, 5, ctypes.c_long, (ctypes.POINTER(ctypes.c_long),), ctypes.byref(ro))
                        if not ro.value:
                            b = oleaut32.SysAllocString(text_val)
                            try:
                                hr = _vcall(vp.ptr, 3, ctypes.c_long, (ctypes.c_void_p,), b)
                                if hr >= 0:
                                    used_vp = True
                                    exec_method = "ValuePattern.SetValue"
                            finally:
                                oleaut32.SysFreeString(b)
                if not used_vp:
                    if matched_meta["center"]:
                        _send_mouse_click(matched_meta["center"][0], matched_meta["center"][1], "left", False)
                    _vcall(matched_el.ptr, 3, ctypes.c_long, ())  # SetFocus
                    _send_unicode_text(text_val, clear_first=True)
                    exec_method = "Focus+SendInputUnicode"

            elif action == "focus":
                _vcall(matched_el.ptr, 3, ctypes.c_long, ())
                exec_method = "SetFocus"

            elif action in ("click", "invoke") and action != "right_click":
                invoked = False
                for pat_id, iid, slot, label in (
                    (UIA_InvokePatternId, IID_IUIAutomationInvokePattern, 3, "InvokePattern.Invoke"),
                    (UIA_TogglePatternId, IID_IUIAutomationTogglePattern, 3, "TogglePattern.Toggle"),
                    (UIA_SelectionItemPatternId, IID_IUIAutomationSelectionItemPattern, 3, "SelectionItemPattern.Select"),
                    (UIA_ExpandCollapsePatternId, IID_IUIAutomationExpandCollapsePattern, 3, "ExpandCollapsePattern.Expand"),
                ):
                    pat = _get_pattern(matched_el, pat_id, iid)
                    if pat is not None:
                        with pat:
                            hr = _vcall(pat.ptr, slot, ctypes.c_long, ())
                            if hr >= 0:
                                invoked = True
                                exec_method = label
                                break

                if not invoked and click_fallback and action != "invoke":
                    if matched_meta["center"]:
                        _send_mouse_click(matched_meta["center"][0], matched_meta["center"][1], "left", False)
                        exec_method = "SendInput.LeftClick"
                    else:
                        return {
                            "ok": False,
                            "error": "Element has no invoke pattern and empty bounding rectangle",
                            "element": matched_meta,
                            "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
                        }
                elif not invoked:
                    return {
                        "ok": False,
                        "error": "No supported UIA invoke pattern on element",
                        "element": matched_meta,
                        "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
                    }

            elif action in ("double_click", "right_click"):
                if not matched_meta["center"]:
                    return {"ok": False, "error": "Element has empty bounding rectangle", "element": matched_meta}
                _send_mouse_click(
                    matched_meta["center"][0],
                    matched_meta["center"][1],
                    button="right" if action == "right_click" else "left",
                    double_click=(action == "double_click"),
                )
                exec_method = f"SendInput.{action}"

            return {
                "ok": True,
                "strategy": strategy,
                "method": exec_method,
                "element": matched_meta,
                "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
            }
        finally:
            if matched_el is not root:
                matched_el.release()
    finally:
        root.release()
        cache_req.release()


def computer_uia_dump_tree(
    max_depth: int = 4,
    active_window_only: bool = True,
    window_hwnd: Optional[int] = None,
    include_offscreen: bool = False,
    max_nodes: int = 250,
) -> Dict[str, Any]:
    """Dumps a clean, bounded UIA element hierarchy using batched CacheRequest calls."""
    t0 = time.perf_counter_ns()
    uia = _get_uia()
    cache_req = _create_standard_cache_request(uia, TreeScope_Element)
    try:
        root = _get_target_root(uia, cache_req, window_hwnd, active_window_only)
    except Exception as exc:
        cache_req.release()
        return {"ok": False, "error": f"Failed to acquire root element: {exc}"}

    node_count = 0
    truncated = False

    try:
        with _get_control_walker(uia) as walker:
            def _walk(el: ComPtr, depth: int) -> Optional[Dict[str, Any]]:
                nonlocal node_count, truncated
                if node_count >= max_nodes:
                    truncated = True
                    return None

                meta = _read_cached_element(el)
                if depth > 0 and not include_offscreen and meta["is_offscreen"]:
                    return None

                node_count += 1
                node: Dict[str, Any] = {
                    "depth": depth,
                    "name": meta["name"],
                    "control_type": meta["control_type"],
                    "automation_id": meta["automation_id"],
                    "center": meta["center"],
                    "is_enabled": meta["is_enabled"],
                    "has_focus": meta["has_focus"],
                    "children": [],
                }

                if depth < max_depth and node_count < max_nodes:
                    child_ptr = ctypes.c_void_p()
                    _vcall(
                        walker.ptr, 10, ctypes.c_long,
                        (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                        el.ptr, cache_req.ptr, ctypes.byref(child_ptr),
                    )
                    cur_ptr = child_ptr.value
                    while cur_ptr and node_count < max_nodes:
                        with ComPtr(cur_ptr) as child_el:
                            c_node = _walk(child_el, depth + 1)
                            if c_node is not None:
                                node["children"].append(c_node)
                            sib_ptr = ctypes.c_void_p()
                            _vcall(
                                walker.ptr, 12, ctypes.c_long,
                                (ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)),
                                child_el.ptr, cache_req.ptr, ctypes.byref(sib_ptr),
                            )
                            cur_ptr = sib_ptr.value
                return node

            tree = _walk(root, 0)
            return {
                "ok": True,
                "node_count": node_count,
                "truncated": truncated,
                "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
                "tree": tree,
            }
    finally:
        root.release()
        cache_req.release()


# ---------------------------------------------------------------------------
# Smart Wait (Window Readiness + UI Stabilization)
# ---------------------------------------------------------------------------
def _get_window_title(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def _is_window_responsive(hwnd: int, timeout_ms: int = 100) -> bool:
    if not hwnd or not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return False
    res = ctypes.c_size_t(0)
    ok = user32.SendMessageTimeoutW(hwnd, WM_NULL, 0, 0, SMTO_ABORTIFHUNG, timeout_ms, ctypes.byref(res))
    return bool(ok)


def computer_smart_wait(
    window_hwnd: Optional[int] = None,
    title_contains: Optional[str] = None,
    wait_for_name: Optional[str] = None,
    wait_for_automation_id: Optional[str] = None,
    wait_for_control_type: Optional[str] = None,
    settle_ms: int = 150,
    timeout_ms: int = 5000,
) -> Dict[str, Any]:
    """
    Adaptive wait that returns immediately once:
      1. Target window is visible and responsive (not hung),
      2. Optional title / UIA target element is present, AND
      3. Top-level UIA tree fingerprint remains unchanged for `settle_ms`.
    """
    t0 = time.perf_counter_ns()
    deadline_ns = t0 + timeout_ms * 1_000_000
    polls = 0
    last_sig: Optional[Tuple[Any, ...]] = None
    stable_since_ns: Optional[int] = None
    interval_s = 0.025

    while True:
        polls += 1
        now_ns = time.perf_counter_ns()
        hwnd = window_hwnd or user32.GetForegroundWindow()
        title = _get_window_title(hwnd) if hwnd else ""

        responsive = _is_window_responsive(hwnd, timeout_ms=80)
        title_ok = (title_contains is None) or (title_contains.lower() in title.lower())

        element_ok = True
        if responsive and title_ok and any([wait_for_name, wait_for_automation_id, wait_for_control_type]):
            snap = computer_uia_dump_tree(max_depth=3, active_window_only=True, window_hwnd=hwnd, max_nodes=120)
            element_ok = False
            if snap.get("ok") and snap.get("tree"):
                stack = [snap["tree"]]
                while stack:
                    cur = stack.pop()
                    meta_like = {
                        "name": cur["name"],
                        "control_type": cur["control_type"],
                        "control_type_id": CONTROL_TYPE_MAP.get(cur["control_type"], -1),
                        "automation_id": cur["automation_id"],
                    }
                    if cur["depth"] > 0 and _matches_filter(
                        meta_like, wait_for_name, wait_for_control_type, wait_for_automation_id, "contains"
                    ):
                        element_ok = True
                        break
                    stack.extend(cur.get("children", []))

        if responsive and title_ok and element_ok:
            snap = computer_uia_dump_tree(max_depth=2, active_window_only=True, window_hwnd=hwnd, max_nodes=60)
            children_sig = tuple(
                (c["name"], c["control_type"], c["automation_id"])
                for c in (snap.get("tree") or {}).get("children", [])
            )
            sig = (hwnd, title, snap.get("node_count", 0), children_sig)

            if sig == last_sig:
                if stable_since_ns is None:
                    stable_since_ns = now_ns
                if (now_ns - stable_since_ns) >= settle_ms * 1_000_000:
                    return {
                        "ok": True,
                        "stabilized": True,
                        "hwnd": int(hwnd),
                        "title": title,
                        "polls": polls,
                        "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
                    }
            else:
                last_sig = sig
                stable_since_ns = now_ns
        else:
            last_sig = None
            stable_since_ns = None

        if time.perf_counter_ns() >= deadline_ns:
            return {
                "ok": False,
                "stabilized": False,
                "reason": "timeout",
                "hwnd": int(hwnd) if hwnd else 0,
                "title": title,
                "responsive": responsive,
                "title_ok": title_ok,
                "element_ok": element_ok,
                "polls": polls,
                "elapsed_ms": round((time.perf_counter_ns() - t0) / 1_000_000, 2),
            }

        time.sleep(interval_s)
        interval_s = min(0.080, interval_s * 1.35)
