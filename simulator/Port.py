from simulator.Address import Address
from simulator.Frame import Frame
from simulator.Global import Global


class Port:

    def __init__(self, parent, index):
        """ Create a port; parent is the Host/Switch that contains that port """
        self._parent = parent
        self._index = index
        self._to = None
        self._addr = None
        self._promiscuous = False

    def log(self, msg: str):
        """Log a message originating from this port via Global.log."""
        Global.log(self, msg)

    def is_connected(self):
        """ Test if the port is connected """
        return self._to is not None

    def connect(self, to: "Port", recurse=True):
        """ Connect a port to another port, bidirectional connection """
        if self._to is not None:
            raise Exception(f"port re-wiring is not allowed ({self}--{to})" + \
                    "disconect before if intentional")
        self._to = to
        if recurse:
            to.connect(self, recurse=False)

    def disconnect(self, recurse=True):
        """ Disconnect port """
        if self._to is None:
            return
        if recurse:
            self._to.disconnect(recurse=False)
        self._to = None

    def set_address(self, addr: Address):
        """ Associate an address to this port
            will cause frames to be filtered based on that address
        """
        self._addr = addr

    def get_address(self):
        return self._addr

    def get_index(self):
        return self._index

    def enable_promiscuous(self):
        """ Allow disabling filtering even if an address is set """
        self._promiscuous = True

    def transmit(self, frame: Frame):
        """ Transmission through port """
        if self._to is None:
            return
        self.log("transmits")
        self._to.handle_frame(frame)

    def handle_frame(self, frame: Frame):
        """ Reception by port """
        self.log("receives")

        # If port has an address, filter based on address/broadcast
        if not self._promiscuous and \
                self._addr is not None and \
                (frame.dst not in [Address.BROADCAST, self._addr]):
            return

        # Deliver to parent
        self._parent.handle_frame(self, frame)

    def __str__(self):
        return f"{self._parent.name}.{self._index}"

    __repr__ = __str__
