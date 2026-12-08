from typing import Optional

from simulator.Address import Address


class Frame:

    __cnt = 0

    def __init__(self, src: Address, dst: Address, payload: Optional[str] =None):
        self.src = src
        self.dst = dst
        self._payload = payload
        self.__cnt = Frame.__cnt
        Frame.__cnt += 1

    def __str__(self):
        return f"Frame(src={self.src}, dst={self.dst}, id={self.__cnt}" + \
                (f", payload=\"{self._payload}\"" if self._payload is not None else "") + \
                ")"

    __repr__ = __str__
