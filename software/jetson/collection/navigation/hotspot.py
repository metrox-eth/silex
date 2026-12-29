"""Select the Go2 access point mode for this dimOS instance before opening the link."""

from dimos.robot.unitree.connection import WebRTCConnectionMethod
from observe_go import UnitreeWebRTCConnection, check_route, Path


class Hotspot(UnitreeWebRTCConnection):
    def connect(self):
        if self.ip != "192.168.12.1":
            raise ValueError("Expected direct robot hotspot")
        self.conn.connectionMethod = WebRTCConnectionMethod.LocalAP
        super().connect()


def connect():
    check_route()
    return Hotspot(
        "192.168.12.1",
        mode="mcf",
        velocity_api=True,
        aes_128_key=(Path.home() / ".config/silex/go2.key").read_text().strip(),
    )
