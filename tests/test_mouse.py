from contextlib import nullcontext
import unittest

from razer_mouse_poller.hid import Device
from razer_mouse_poller.mouse import Mouse, MouseError
from razer_mouse_poller.protocol import (DeviceBusy, ProtocolError, RATES, checksum,
                                       decode_rate, request, validate_response)


class FakeHid:
    def __init__(self):
        self.rate = 1000
        self.sent = []
        self.closed = False
        self.ignore_write = False
        self.fail_get = False
        self.busy_count = 0
        self.found = [Device(r"\\?\hid#vid_1532&pid_006e&mi_00#test", 1, 2, 91)]

    def exclusive(self):
        return nullcontext()

    def devices(self):
        return self.found

    def open(self, path):
        return 1

    def close(self, handle):
        self.closed = True

    def set_feature(self, handle, report):
        self.sent.append(report)

    def get_feature(self, handle, length):
        if self.fail_get:
            raise OSError("Unplugged")
        response = bytearray(self.sent[-1])
        if self.busy_count:
            self.busy_count -= 1
            response[1] = 1
        else:
            response[1] = 2
            if response[8] == 5 and not self.ignore_write:
                self.rate = decode_rate(response)
            response[9] = RATES[self.rate]
        response[89] = checksum(response)
        return bytes(response)


class ProtocolTests(unittest.TestCase):
    def response(self, hz=1000):
        # Real GET response captured from the user's 1532:006E mouse, shortened
        # here by constructing its known zero-filled tail.
        result = bytearray.fromhex("00 02 ff 00 00 00 01 00 85 01") + bytearray(81)
        result[9] = RATES[hz]
        result[89] = checksum(result)
        return result

    def test_read_wire_packet(self):
        expected = bytes.fromhex("00 00 ff 00 00 00 01 00 85 00") + bytes(79) + bytes.fromhex("84 00")
        self.assertEqual(request(), expected)

    def test_exact_write_packets(self):
        for hz, code, crc in ((125, 8, 12), (500, 2, 6), (1000, 1, 5)):
            with self.subTest(hz=hz):
                expected = bytes.fromhex("00 00 ff 00 00 00 01 00 05") + bytes([code]) + bytes(79) + bytes([crc, 0])
                self.assertEqual(request(hz), expected)

    def test_no_unofficial_rates(self):
        for hz in (0, 250, 8000, -1, "500", 500.0, True):
            with self.subTest(hz=hz), self.assertRaises(ValueError):
                request(hz)

    def test_all_supported_responses(self):
        for hz in RATES:
            data = self.response(hz)
            validate_response(data, request())
            self.assertEqual(decode_rate(data), hz)

    def test_corruption_and_truncation(self):
        damaged = self.response()
        damaged[9] ^= 1
        for data in (damaged, self.response()[:-1], self.response() + b"\x00"):
            with self.assertRaises(ProtocolError):
                validate_response(data, request())

    def test_wrong_command_and_transaction(self):
        for offset in (0, 2, 3, 5, 6, 7, 8, 90):
            data = self.response()
            data[offset] ^= 1
            data[89] = checksum(data)
            with self.subTest(offset=offset), self.assertRaises(ProtocolError):
                validate_response(data, request())

    def test_rejected_statuses(self):
        for status in (0, 3, 4, 5, 255):
            data = self.response()
            data[1] = status
            with self.subTest(status=status), self.assertRaises(ProtocolError):
                validate_response(data, request())

    def test_busy(self):
        data = self.response()
        data[1] = 1
        with self.assertRaises(DeviceBusy):
            validate_response(data, request())

    def test_unknown_rate(self):
        data = self.response()
        data[9] = 4
        with self.assertRaises(ProtocolError):
            decode_rate(data)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.hid = FakeHid()
        self.mouse = Mouse(self.hid, sleep=lambda _: None)

    def test_read_never_changes_rate(self):
        self.assertEqual(self.mouse.read_rate(), 1000)
        self.assertEqual([p[8] for p in self.hid.sent], [0x85])
        self.assertTrue(self.hid.closed)

    def test_write_then_independent_readback(self):
        self.assertEqual(self.mouse.set_rate(125), 125)
        self.assertEqual([p[8] for p in self.hid.sent], [0x85, 5, 0x85])
        self.assertTrue(self.hid.closed)

    def test_setting_current_rate_does_not_write(self):
        self.assertEqual(self.mouse.set_rate(1000), 1000)
        self.assertEqual([p[8] for p in self.hid.sent], [0x85])

    def test_failed_readback_is_not_reported_as_success(self):
        self.hid.ignore_write = True
        with self.assertRaisesRegex(MouseError, "reports 1000"):
            self.mouse.set_rate(500)

    def test_unplug_releases_handle_without_retrying(self):
        self.hid.fail_get = True
        with self.assertRaises(OSError):
            self.mouse.read_rate()
        self.assertEqual(len(self.hid.sent), 1)
        self.assertTrue(self.hid.closed)

    def test_missing_mouse(self):
        self.hid.found = []
        with self.assertRaisesRegex(MouseError, "not connected"):
            self.mouse.read_rate()
        self.assertEqual(self.hid.sent, [])

    def test_reject_wrong_interface_or_capabilities(self):
        for device in (Device("hid#vid_1532&pid_006e&mi_02#test", 1, 6, 91),
                       Device("hid#vid_1532&pid_006e&mi_00#test", 1, 2, 90),
                       Device("hid#vid_1532&pid_006e&mi_00#test", 1, 6, 91)):
            self.hid.found = [device]
            with self.assertRaises(MouseError):
                self.mouse.set_rate(500)
        self.assertEqual(self.hid.sent, [])

    def test_ambiguous_mouse_selection(self):
        self.hid.found *= 2
        with self.assertRaisesRegex(MouseError, "More than one"):
            self.mouse.set_rate(500)
        self.assertEqual(self.hid.sent, [])

    def test_busy_recovery_is_bounded(self):
        self.hid.busy_count = 2
        self.assertEqual(self.mouse.read_rate(), 1000)
        self.assertEqual(len(self.hid.sent), 3)
        self.hid.busy_count = 50
        self.hid.sent.clear()
        with self.assertRaises(DeviceBusy):
            self.mouse.read_rate()
        self.assertEqual(len(self.hid.sent), 5)

    def test_invalid_rate_never_reaches_device(self):
        with self.assertRaises(ValueError):
            self.mouse.set_rate(250)
        self.assertEqual(self.hid.sent, [])


if __name__ == "__main__":
    unittest.main()
