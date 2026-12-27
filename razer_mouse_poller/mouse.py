"""Detect the one supported mouse and verify every requested change."""

from contextlib import contextmanager
import time

from .hid import WindowsHid
from .protocol import (DeviceBusy, ProtocolError, REPORT_LENGTH, decode_rate,
                       request, validate_response)


class MouseError(Exception):
    pass


class Mouse:
    def __init__(self, hid=None, sleep=time.sleep):
        self.hid = hid if hid is not None else WindowsHid()
        self.sleep = sleep

    @contextmanager
    def _connected(self):
        with self.hid.exclusive():
            devices = self.hid.devices()
            candidates = [d for d in devices if "&mi_00#" in d.path.lower()
                          and d.feature_length == REPORT_LENGTH
                          and (d.usage_page, d.usage) == (1, 2)]
            if not candidates:
                if devices:
                    raise MouseError("Mouse found, but its polling interface is unavailable. Reconnect it and reopen the controls.")
                raise MouseError("Mouse not connected. Connect your DeathAdder Essential (RZ01-0254) and reopen the controls.")
            if len(candidates) != 1:
                raise MouseError("More than one matching mouse is connected. Leave only the mouse you want to change connected.")
            handle = self.hid.open(candidates[0].path)
            try:
                yield handle
            finally:
                self.hid.close(handle)

    def _exchange(self, handle, rate=None):
        sent = request(rate)
        # Only retry an explicit busy response. Other failures are shown to the
        # user; never silently write again after an ambiguous transport error.
        for attempt in range(5):
            self.hid.set_feature(handle, sent)
            self.sleep(0.03)
            response = self.hid.get_feature(handle, REPORT_LENGTH)
            try:
                validate_response(response, sent)
                return response
            except DeviceBusy:
                if attempt == 4:
                    raise
                self.sleep(0.05)
        raise ProtocolError("No mouse response.")

    def read_rate(self):
        with self._connected() as handle:
            return decode_rate(self._exchange(handle))

    def set_rate(self, rate):
        request(rate)  # Validate before opening hardware.
        with self._connected() as handle:
            current = decode_rate(self._exchange(handle))
            if current == rate:
                return current
            try:
                self._exchange(handle, rate)
                self.sleep(0.1)
                actual = decode_rate(self._exchange(handle))
            except (OSError, ProtocolError) as error:
                raise MouseError(f"Could not confirm the change. Reopen the controls to check the current rate. {error}") from error
            if actual != rate:
                raise MouseError(f"Requested {rate} Hz, but the mouse reports {actual} Hz. Close Synapse and try again.")
            return actual
