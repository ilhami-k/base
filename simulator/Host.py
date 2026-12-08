from typing import Optional

from simulator.Address import Address
from simulator.Frame import Frame
from simulator.Global import Global
from simulator.Port import Port


class Host:

    def __init__(self, name, addr: Address, num_ports=1):
        self.name = name
        self.ports = [ Port(self, i) for i in range(num_ports) ]
        self.ports[0].set_address(addr)

    def log(self, msg: str):
        """Log a message originating from this host via Global.log."""
        Global.log(self.name, msg)

    def get_address(self) -> Address:
        return self.ports[0].get_address()

    def handle_frame(self, in_port: Port, frame: Frame):
        self.log(f"receives {frame} on port {in_port}")

    def send(self, dst: Address, payload: Optional[str]=None, port_index: int =0, src: Optional[Address] =None):
        """ Send a frame from that host
            Output port defaults to 0 (may be overriden)
            Source address defaults to the port's address (may be overriden)
        """
        out_port = self.ports[port_index]
        if src is None:
            src = out_port.get_address()
        frame = Frame(src, dst, payload)
        self.log(f"sends {frame} via port {out_port}")
        out_port.transmit(frame)