"""Exercise the offline serial framing API used by WMB controllers."""

import pytest

from pymodbus.client import ModbusFrameGenerator
from pymodbus.framer import FramerType
from pymodbus.pdu.register_message import ReadInputRegistersRequest


@pytest.mark.parametrize(
    ("kind", "expected", "response"),
    [
        (FramerType.RTU, bytes.fromhex("01040000000271cb"), bytes.fromhex("010304000a000b9bf6")),
        (FramerType.ASCII, b":010400000002F9\r\n", b":010304000A000BE3\r\n"),
    ],
)
def test_offline_framing(kind, expected, response):
    """Build a request and decode a frame received from a different unit."""
    with ModbusFrameGenerator(framer=kind, slave=1) as generator:
        assert generator.read_input_registers(0, count=2) == expected
        assert not generator.connected
        assert not generator.is_socket_open()
        assert generator.send(expected) == len(expected)
        assert generator.recv(256) == b""
        input_request = ReadInputRegistersRequest(dev_id=7, address=0, count=2)
        assert generator.build_request(input_request) == expected
        assert input_request.dev_id == 7
    result = ModbusFrameGenerator(framer=kind, slave=22).parse_response(response)
    assert result.dev_id == 1
    assert result.registers == [10, 11]


def test_invalid_rtu_response():
    """Reject truncated data and frames with invalid checksums."""
    generator = ModbusFrameGenerator()
    for response in [b"", b"\x01\x04", bytes.fromhex("010304000a000b9b00")]:
        with pytest.raises(ValueError):
            generator.parse_response(response)


def test_exception_response():
    """Keep the responding address and Modbus exception code."""
    response = ModbusFrameGenerator().parse_response(bytes.fromhex("01840b02c7"))
    assert response.dev_id == 1
    assert response.function_code == 0x84
    assert response.exception_code == 0x0B
