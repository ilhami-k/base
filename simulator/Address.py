from typing import List, Optional


class Address:

    BROADCAST : Optional["Address"] = None
    _next :int = 0

    def __init__(self, octets: List[int]):
        self._octets = octets
        if len(self._octets) != 6:
            raise ValueError("address must be 6 octets")
        if not all(isinstance(x, int) and 0 <= x <= 255 for x in self._octets):
            raise ValueError("address octets must be integers in range 0-255")

    @classmethod
    def from_string(cls, addr: str) -> "Address":
        """ create an address from a string with format xx-xx-xx-xx-xx-xx,
            where xx is in hexadecimal, leading zeros may be omitted """
        octets_hex = addr.split("-")
        octets = [int(h, 16) for h in octets_hex]
        return Address(octets) 

    @classmethod
    def next(cls) -> "Address":
        """ generate the next address sequentially
            will produce 00-00-00-00-00-01, 00-00-00-00-00-02, and so on
        """
        cls._next += 1
        n = int(cls._next)
        octets = []
        for _ in range(6):
            octets.append(n % 256)
            n //= 256
        return Address(list(reversed(octets)))

    def is_group(self) -> bool:
        """ Test if address has the group bit set (multicast/broadcast) """
        return self._octets[0] & 0x01 != 0

    def is_broadcast(self) -> bool:
        """ Test if the address is the broadcast address """
        return self == Address.BROADCAST

    def __str__(self) -> str:
        return "-".join(f"{x:02X}" for x in self._octets)

    __repr__ = __str__

    def __eq__(self, o) -> bool:
        if o is None:
            return False
        if not isinstance(o, Address):
            return NotImplemented
        return len(self._octets) == len(o._octets) \
                and all(self._octets[i] == o._octets[i] for i in range(len(self._octets)))

Address.BROADCAST = Address.from_string("ff-ff-ff-ff-ff-ff")
