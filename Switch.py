from typing import Optional

from simulator.Address import Address
from simulator.Frame import Frame
from simulator.Global import Global
from simulator.Port import Port
from simulator.SwitchingTable import SwitchingTable


class Switch:
    MAX_TEMPEST_COUNT: int = 10

    def __init__(self, name: str, num_ports=2, max_entries=5):
        self.name = name
        self.table = SwitchingTable(max_entries)
        self.ports = [ Port(self, i) for i in range(num_ports) ]
        self._tempest_count = 0

    def log(self, msg: str):
        """Log a message originating from this switch via Global.log."""
        Global.log(self.name, msg)

    def __valid_port(self, port: Port):
        if port not in self.ports:
            raise Exception(f"{port} is not part of switch {self.name}")

    def learn(self, addr: Address, port: Port):
        """Associate MAC address addr with port in the switching table.

        If addr is already present, its port and ageing timer are updated (UPDATED).
        Otherwise, it is inserted into the first free slot (LEARNED), unless the table is full (FULL).
        """
        port_index = port.get_index()
        (match_index, empty_index) = self.table.exact_match(addr)
        if match_index is not None:
            self.table.set(match_index, addr, port_index)
            status = "UPDATED"
        elif empty_index is not None:
            self.table.set(empty_index, addr, port_index)
            status = "LEARNED"
        else:
            status = "FULL"
        self.log(f"{status}, {addr} on port index {port_index}")

    def lookup(self, addr: Address) -> Optional[Port]:
        """Look up addr in the switching table and return the associated Port object,
        or None if addr is not currently known.
        """
        (match_index, _) = self.table.exact_match(addr)
        if match_index is None:
            return None
        port_index = self.table.get(match_index)[1]
        return self.ports[port_index]

    def flood(self, frame: Frame, excl_port: Port):
        """Transmit through all ports, except excl_port."""
        for out_port in self.ports:
            if out_port is excl_port:
                continue
            self.send(frame, out_port)

    def send(self, frame: Frame, out_port: Port):
        """Transmit frame through the specified out_port."""
        self.log(f"sends {frame} via port {out_port}")
        out_port.transmit(frame)

    def _guard_against_tempest_enter(self):
        self._tempest_count += 1
        if self._tempest_count > self.MAX_TEMPEST_COUNT:
            raise Exception(
                f"Frame looping back to switch {self.name} "
                f"(exceeded {self.MAX_TEMPEST_COUNT} passages)"
            )

    def _guard_against_tempest_leave(self):
        self._tempest_count -= 1

    def _guard_decorator(func):
        def wrapper(self, *args, **kwargs):
            self._guard_against_tempest_enter()
            try:
                return func(self, *args, **kwargs)
            finally:
                self._guard_against_tempest_leave()
        return wrapper

    @_guard_decorator
    def handle_frame(self, in_port: Port, frame: Frame):
        """Process an incoming Ethernet frame received on switch port in_port."""
        self.__valid_port(in_port)

        self.log("aging entries")
        removed = self.table.age_entries()
        if len(removed) > 0:
            for (addr, port, time) in removed:
                self.log(f"\tentry for {addr} removed")
        else:
            self.log("\tno entry removed")

        self.log(f"receives {frame} on port {in_port}")

        # TODO: complete switching logic (learning, forwarding, filtering, flooding)
        self.learn(frame.src,in_port)
        if (frame.dst.is_broadcast()):
            self.log("BROADCAST")
            self.flood(frame,in_port)
            return
        dest_port = self.lookup(frame.dst)
        if ((dest_port)is not None):
            if(dest_port != in_port):
                self.log(f"FORWARD to {dest_port}")
                self.send(frame,dest_port)
            else:
                self.log("FILTER")
        else:
            self.log("FLOOD")
            self.flood(frame,in_port)

