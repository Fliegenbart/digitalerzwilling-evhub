from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from .models import AdapterConfig


class AdapterPlugin(ABC):
    """Common plugin contract for HIL/SIL protocol adapters."""

    @abstractmethod
    def connect(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def read(self) -> dict[str, float | int | bool | str]:
        raise NotImplementedError

    @abstractmethod
    def write(self, setpoints: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def health(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def clock_sync(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def shutdown(self) -> None:
        raise NotImplementedError


@dataclass
class _StubAdapter(AdapterPlugin):
    config: AdapterConfig
    protocol: str
    connected: bool = False
    last_setpoints: dict[str, Any] = field(default_factory=dict)

    def connect(self) -> None:
        self.connected = True

    def read(self) -> dict[str, float | int | bool | str]:
        return {
            "connected": self.connected,
            "endpoint": self.config.endpoint,
            "protocol": self.protocol,
        }

    def write(self, setpoints: dict[str, Any]) -> None:
        self.last_setpoints = dict(setpoints)

    def health(self) -> dict[str, Any]:
        return {
            "adapter": self.protocol,
            "connected": self.connected,
            "endpoint": self.config.endpoint,
            "mapped_signals": len(self.config.mapping),
        }

    def clock_sync(self) -> dict[str, Any]:
        return {
            "adapter": self.protocol,
            "clock_state": "synchronized",
            "offset_ms": 0.0,
        }

    def shutdown(self) -> None:
        self.connected = False


class ModbusAdapter(_StubAdapter):
    def __init__(self, config: AdapterConfig) -> None:
        super().__init__(config=config, protocol="modbus")


class MqttAdapter(_StubAdapter):
    def __init__(self, config: AdapterConfig) -> None:
        super().__init__(config=config, protocol="mqtt")


class OpcUaAdapter(_StubAdapter):
    def __init__(self, config: AdapterConfig) -> None:
        super().__init__(config=config, protocol="opcua")


def build_adapters(configs: list[AdapterConfig]) -> list[AdapterPlugin]:
    adapters: list[AdapterPlugin] = []
    for cfg in configs:
        if not cfg.enabled:
            continue
        if cfg.name == "modbus":
            adapters.append(ModbusAdapter(cfg))
        elif cfg.name == "mqtt":
            adapters.append(MqttAdapter(cfg))
        elif cfg.name == "opcua":
            adapters.append(OpcUaAdapter(cfg))
    return adapters
