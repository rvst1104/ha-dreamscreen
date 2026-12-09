"""In-process stand-in for the UDP transport, simulating one DreamScreen 4K."""

from __future__ import annotations

from collections.abc import Callable

from aiodreamscreen import Command, DreamScreenTimeoutError, Packet
from aiodreamscreen.const import FLAG_RESPONSE, FLAGS_WRITE_UNICAST, ProductId
from aiodreamscreen.state import encode_name

HOST = "192.168.1.50"
SERIAL = "0A1B2C3D"
STATE_FLAGS = 0x60


def make_4k_payload(*, name: str = "Wohnzimmer", mode: int = 1) -> bytes:
    """Return a complete DreamScreen 4K state payload."""
    data = bytearray(140)
    data[0:16] = encode_name(name)
    data[16:32] = encode_name("Group")
    data[33] = mode
    data[34] = 85
    data[40:43] = bytes((255, 237, 170))
    data[43:46] = bytes((255, 255, 255))
    data[52] = 1
    data[59:62] = bytes((5, 5, 5))
    data[62] = 5
    data[63] = 20
    data[69] = 1
    data[75:91] = encode_name("Apple TV")
    data[91:107] = encode_name("VU+")
    data[107:123] = encode_name("")
    data[123] = 1
    data[124] = 1
    data[125] = 1
    data[127] = 3
    data[129] = 0b011
    data[130:132] = bytes((1, 6))
    data[132:134] = bytes((5, 6))
    data[134] = 2  # color boost medium, as on a real 4K
    data[135] = 1
    data[139] = 1
    return bytes(data) + bytes((ProductId.DREAMSCREEN_4K,))


class FakeTransport:
    """Duck-typed DreamScreenTransport answering like a real 4K."""

    def __init__(self) -> None:
        self.payload = make_4k_payload()
        self.serial: str | None = SERIAL
        self.online = True
        self.sent: list[tuple[bytes, str]] = []
        self.listeners: list[tuple[Callable[[Packet, str], None], str | None]] = []
        self.closed = False

    @property
    def is_closed(self) -> bool:
        return self.closed

    def close(self) -> None:
        self.closed = True

    def writes(self) -> list[tuple[int, bytes]]:
        """Return (command, payload) of every write sent."""
        result = []
        for data, _host in self.sent:
            command = (data[4] << 8) | data[5]
            if data[3] & 0x01:
                result.append((command, data[6:-1]))
        return result

    def _answer(self, data: bytes) -> Packet | None:
        command = (data[4] << 8) | data[5]
        if not self.online:
            return None
        if command == Command.CURRENT_STATE:
            return Packet(0xFF, STATE_FLAGS, command, self.payload)
        if command == Command.SERIAL_NUMBER and self.serial:
            return Packet(0, FLAG_RESPONSE, command, bytes.fromhex(self.serial))
        if command == Command.PING:
            return Packet(0, FLAG_RESPONSE, command, b"\x01")
        return None

    def send(self, data: bytes, host: str) -> None:
        self.sent.append((data, host))
        command = (data[4] << 8) | data[5]
        if command == Command.CURRENT_STATE and host.endswith(".255"):
            if (answer := self._answer(data)) is not None:
                self.deliver(answer, HOST)

    async def request(
        self,
        data: bytes,
        host: str,
        matcher: Callable[[Packet], bool],
        *,
        timeout: float,  # noqa: ASYNC109
        reply_host: str | None = None,
    ) -> Packet:
        self.sent.append((data, host))
        answer = self._answer(data) if host == HOST else None
        if answer is None or not matcher(answer):
            msg = f"No answer from {host} within {timeout}s"
            raise DreamScreenTimeoutError(msg)
        self.deliver(answer, host)
        return answer

    def add_listener(
        self, callback: Callable[[Packet, str], None], host: str | None = None
    ) -> Callable[[], None]:
        item = (callback, host)
        self.listeners.append(item)
        return lambda: self.listeners.remove(item)

    def deliver(self, packet: Packet, host: str) -> None:
        for callback, wanted in list(self.listeners):
            if wanted in (None, host):
                callback(packet, host)

    def push_write(self, command: int, payload: bytes) -> None:
        """Simulate a change the device reports on its own."""
        self.deliver(Packet(0, FLAGS_WRITE_UNICAST, command, payload), HOST)
