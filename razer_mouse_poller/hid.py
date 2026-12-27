"""Small Windows HID wrapper. Uses the existing Windows driver, with no driver install."""

import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass
import os
from contextlib import contextmanager


class HidError(OSError):
    pass


class GUID(C.Structure):
    _fields_ = [("Data1", W.DWORD), ("Data2", W.WORD), ("Data3", W.WORD),
                ("Data4", C.c_ubyte * 8)]


class InterfaceData(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("InterfaceClassGuid", GUID),
                ("Flags", W.DWORD), ("Reserved", C.c_size_t)]


class Attributes(C.Structure):
    _fields_ = [("Size", W.ULONG), ("VendorID", W.USHORT),
                ("ProductID", W.USHORT), ("VersionNumber", W.USHORT)]


class Caps(C.Structure):
    _fields_ = [("Usage", W.USHORT), ("UsagePage", W.USHORT),
                ("InputReportByteLength", W.USHORT), ("OutputReportByteLength", W.USHORT),
                ("FeatureReportByteLength", W.USHORT), ("Reserved", W.USHORT * 17),
                ("Counts", W.USHORT * 10)]


@dataclass(frozen=True)
class Device:
    path: str
    usage_page: int
    usage: int
    feature_length: int


class WindowsHid:
    def __init__(self):
        if os.name != "nt":
            raise HidError("This utility requires Windows.")
        self.hid = C.WinDLL("hid", use_last_error=True)
        self.setup = C.WinDLL("setupapi", use_last_error=True)
        self.kernel = C.WinDLL("kernel32", use_last_error=True)
        self._bind(self.hid, "HidD_GetHidGuid", [C.POINTER(GUID)], None)
        self._bind(self.hid, "HidD_GetAttributes", [W.HANDLE, C.POINTER(Attributes)], C.c_ubyte)
        self._bind(self.hid, "HidD_GetPreparsedData", [W.HANDLE, C.POINTER(C.c_void_p)], C.c_ubyte)
        self._bind(self.hid, "HidD_FreePreparsedData", [C.c_void_p], C.c_ubyte)
        self._bind(self.hid, "HidP_GetCaps", [C.c_void_p, C.POINTER(Caps)], W.LONG)
        self._bind(self.hid, "HidD_SetFeature", [W.HANDLE, C.c_void_p, W.ULONG], C.c_ubyte)
        self._bind(self.hid, "HidD_GetFeature", [W.HANDLE, C.c_void_p, W.ULONG], C.c_ubyte)
        self._bind(self.setup, "SetupDiGetClassDevsW", [C.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD], W.HANDLE)
        self._bind(self.setup, "SetupDiEnumDeviceInterfaces", [W.HANDLE, C.c_void_p, C.POINTER(GUID), W.DWORD, C.POINTER(InterfaceData)], W.BOOL)
        self._bind(self.setup, "SetupDiGetDeviceInterfaceDetailW", [W.HANDLE, C.POINTER(InterfaceData), C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p], W.BOOL)
        self._bind(self.setup, "SetupDiDestroyDeviceInfoList", [W.HANDLE], W.BOOL)
        self._bind(self.kernel, "CreateFileW", [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE], W.HANDLE)
        self._bind(self.kernel, "CloseHandle", [W.HANDLE], W.BOOL)
        self._bind(self.kernel, "CreateMutexW", [C.c_void_p, W.BOOL, W.LPCWSTR], W.HANDLE)
        self._bind(self.kernel, "WaitForSingleObject", [W.HANDLE, W.DWORD], W.DWORD)
        self._bind(self.kernel, "ReleaseMutex", [W.HANDLE], W.BOOL)

    @staticmethod
    def _bind(dll, name, args, result):
        fn = getattr(dll, name)
        fn.argtypes, fn.restype = args, result

    @staticmethod
    def _error(action):
        code = C.get_last_error()
        return HidError(f"{action}: {C.FormatError(code).strip()} (Windows error {code})")

    def open(self, path):
        # Zero desired access permits feature requests even on Windows-owned
        # keyboard/mouse collections. Shared access never takes over mouse input.
        handle = self.kernel.CreateFileW(path, 0, 3, None, 3, 0, None)
        if handle == C.c_void_p(-1).value:
            raise self._error("Cannot open the mouse")
        return handle

    def close(self, handle):
        self.kernel.CloseHandle(handle)

    @contextmanager
    def exclusive(self):
        mutex = self.kernel.CreateMutexW(None, False, "Local\\RazerMousePoller_1532_006E")
        if not mutex:
            raise self._error("Cannot coordinate mouse access")
        acquired = False
        try:
            result = self.kernel.WaitForSingleObject(mutex, 0)
            acquired = result in (0, 0x80)  # Object acquired, or abandoned owner.
            if not acquired:
                raise HidError("Another Mouse Poller window is using the mouse. Try again shortly.")
            yield
        finally:
            if acquired:
                self.kernel.ReleaseMutex(mutex)
            self.kernel.CloseHandle(mutex)

    def devices(self):
        guid = GUID()
        self.hid.HidD_GetHidGuid(C.byref(guid))
        info = self.setup.SetupDiGetClassDevsW(C.byref(guid), None, None, 0x12)
        if info == C.c_void_p(-1).value:
            raise self._error("Cannot list USB devices")
        found = []
        try:
            index = 0
            while True:
                item = InterfaceData(cbSize=C.sizeof(InterfaceData))
                if not self.setup.SetupDiEnumDeviceInterfaces(info, None, C.byref(guid), index, C.byref(item)):
                    if C.get_last_error() == 259:
                        break
                    raise self._error("Cannot enumerate USB interfaces")
                index += 1
                size = W.DWORD()
                self.setup.SetupDiGetDeviceInterfaceDetailW(info, C.byref(item), None, 0, C.byref(size), None)
                if not size.value:
                    raise self._error("Cannot read USB interface size")
                detail = C.create_string_buffer(size.value)
                C.cast(detail, C.POINTER(W.DWORD))[0] = 8 if C.sizeof(C.c_void_p) == 8 else 6
                if not self.setup.SetupDiGetDeviceInterfaceDetailW(info, C.byref(item), detail, size, None, None):
                    raise self._error("Cannot read USB interface")
                path = C.wstring_at(C.addressof(detail) + 4)
                if "vid_1532&pid_006e" not in path.lower():
                    continue
                handle = self.open(path)
                try:
                    attributes = Attributes(Size=C.sizeof(Attributes))
                    if not self.hid.HidD_GetAttributes(handle, C.byref(attributes)):
                        raise self._error("Cannot identify the mouse")
                    if (attributes.VendorID, attributes.ProductID) != (0x1532, 0x006E):
                        continue
                    data = C.c_void_p()
                    if not self.hid.HidD_GetPreparsedData(handle, C.byref(data)):
                        raise self._error("Cannot read mouse capabilities")
                    try:
                        caps = Caps()
                        if self.hid.HidP_GetCaps(data, C.byref(caps)) != 0x110000:
                            raise HidError("Windows could not decode the mouse's HID capabilities.")
                        found.append(Device(path, caps.UsagePage, caps.Usage, caps.FeatureReportByteLength))
                    finally:
                        self.hid.HidD_FreePreparsedData(data)
                finally:
                    self.close(handle)
        finally:
            self.setup.SetupDiDestroyDeviceInfoList(info)
        return found

    def set_feature(self, handle, report):
        data = (C.c_ubyte * len(report)).from_buffer_copy(report)
        if not self.hid.HidD_SetFeature(handle, data, len(data)):
            raise self._error("Mouse request failed")

    def get_feature(self, handle, length):
        data = (C.c_ubyte * length)()
        if not self.hid.HidD_GetFeature(handle, data, length):
            raise self._error("Mouse response failed")
        return bytes(data)
