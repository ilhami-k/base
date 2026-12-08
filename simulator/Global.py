class Global:

    _time : int = 0

    @classmethod
    def now(cls) -> int:
        return cls._time

    @classmethod
    def advance_time(cls, offset: int):
        if offset <= 0:
            raise ValueError("time offset cannot be nagative or zero")
        cls._time += offset
        cls.log("Global", f"Time advances {cls._time - offset} -> {cls._time}")

    @classmethod
    def log(cls, entity, msg: str):
        """Log a simulation event with the current timestamp and source entity."""
        print(f"{cls._time:06d} [{entity}] {msg}")
