from dataclasses import dataclass, field


@dataclass
class PDOEntry:
    voltage: float
    current: float

    @property
    def power(self) -> float:
        return self.voltage * self.current


@dataclass
class PowerProfile:
    name: str
    protocol: str
    max_power: float

    pdo_list: list[PDOEntry] = field(default_factory=list)