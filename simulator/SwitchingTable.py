from simulator.Address import Address
from simulator.Global import Global


class SwitchingTable:

    def __init__(self, max_entries=5, ageing_time=20):
        self._max_entries = max_entries
        self.ageing_time = ageing_time
        self._content = [ [None, None, 0] for _ in range(max_entries) ]

    
    def age_entries(self):
        """ Remove any entry that is obsolete """
        removed = []
        for entry in self._content:
            if entry[0] is not None:
                if entry[2] <= Global.now():
                    removed.append( tuple(entry) )
                    entry[0] = None
        return removed

    def exact_match(self, addr: Address):
        """ Find the index of a matching address if any, None if no match is found
            At the same time, finds the first empty entry, None if table is full

            Returns (match_index, empty_index) -- both may be None
        """
        empty_index = None
        match_index = None
        for index in range(len(self._content)):
            entry = self._content[index]
            if empty_index is None and entry[0] is None:
                empty_index = index
            if match_index is None and entry[0] == addr:
                match_index = index
        return (match_index, empty_index)

    def set(self, index: int, addr: Address, port_index: int):
        """ Set the address and port at the given index, resets ageing time """
        entry = self._content[index]
        entry[0] = addr
        entry[1] = port_index
        entry[2] = Global.now() + self.ageing_time

    def get(self, index: int) -> tuple[Address, int]:
        """ Returns the address and port at the given index """
        entry = self._content[index]
        return (entry[0], entry[1])

    def dump(self):
        """ Dumps the switching table content """
        print("Address            Port    Time")
        print("-------------------------------")
        for (addr, port_index, ageing_time) in self._content:
            if addr is None:
                print(f"--                  --      --")
            else:
                print(f"{addr}  {port_index:4d}  {ageing_time - Global.now():6d}")
