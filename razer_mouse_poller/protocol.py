"""Only the documented 1532:006E polling-rate command pair is implemented.

Wire-format reference: OpenRazer driver/razercommon.h, razerchromacommon.c,
and razermouse_driver.c. Windows adds a zero report-ID byte to the 90-byte
Razer report. No DPI, lighting, mode, reset, or firmware commands are exposed.
"""

RATES = {125: 8, 500: 2, 1000: 1}
REPORT_LENGTH = 91
GET_RATE = 0x85
SET_RATE = 0x05


class ProtocolError(Exception):
    pass


class DeviceBusy(ProtocolError):
    pass


def checksum(report):
    value = 0
    for byte in report[3:89]:
        value ^= byte
    return value


def request(rate=None):
    if rate is not None and (type(rate) is not int or rate not in RATES):
        raise ValueError("Choose 125, 500, or 1000 Hz.")
    report = bytearray(REPORT_LENGTH)
    report[2] = 0xFF  # Transaction ID for this model.
    report[6] = 1     # Argument length.
    report[8] = GET_RATE if rate is None else SET_RATE
    report[9] = 0 if rate is None else RATES[rate]
    report[89] = checksum(report)
    return bytes(report)


def validate_response(response, sent):
    if len(response) != REPORT_LENGTH or response[0] != 0:
        raise ProtocolError("The mouse returned an invalid report length or ID.")
    if response[89] != checksum(response):
        raise ProtocolError("The mouse returned a damaged response (checksum mismatch).")
    if response[2:9] != sent[2:9] or response[90] != 0:
        raise ProtocolError("The mouse returned a different command. Close Synapse and reopen the controls.")
    status = response[1]
    if status == 1:
        raise DeviceBusy("The mouse is busy. Try again in a moment.")
    if status != 2:
        reason = {0: "did not complete the request", 3: "rejected the request",
                  4: "timed out", 5: "does not support this request"}.get(status, f"returned status 0x{status:02X}")
        raise ProtocolError(f"The mouse {reason}.")


def decode_rate(response):
    for hz, code in RATES.items():
        if response[9] == code:
            return hz
    raise ProtocolError(f"The mouse reported an unknown polling rate (0x{response[9]:02X}).")
