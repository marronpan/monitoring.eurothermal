"""
Eurotherm wrapper:
- Exposes read_pv(), read_sp(), read_output(), write_sp()
- Uses Communication (SerialModbusClient) when mode == 'serial'
- Simulator returns deterministic/random values for development
"""
import random
import time
from typing import Dict
from .config import settings
from .communication import SerialModbusClient, CommunicationError
import logging

logger = logging.getLogger("eurotherm")

# Default Modbus register addresses (adjust to your device/register map)
# These can be overridden in practice via config or register map docs
REG_PV = int(100)   # e.g., holding register where PV is stored
REG_SP = int(101)   # SP
REG_OUTPUT = int(110)  # output status (coil or register)
REG_REMOTE_SP = int(26)  # if your device uses address 26 for remote SP (per manual)

class Eurotherm:
    def __init__(self, mode: str = "simulator", serial_port: str = "/dev/ttyUSB0", baudrate: int = 9600, unit: int = 1):
        self.mode = mode
        self.unit = unit
        self.client = None
        if mode == "serial":
            self.client = SerialModbusClient(serial_port, baudrate, unit)
        # simple state for simulator
        self._sim_state = {"pv": 25.0, "sp": 30.0, "output": False, "last_update": time.time()}

    def connect(self):
        if self.mode == "serial":
            return self.client.connect()
        logger.info("Simulator mode: no serial connection needed")
        return True

    def close(self):
        if self.mode == "serial":
            return self.client.close()
        return True

    def read_pv(self) -> float:
        if self.mode == "serial":
            try:
                regs = self.client.read_holding_registers(REG_PV, count=2)  # maybe 2 regs for float
                # naive conversion: combine regs to 32-bit int -> float via IEEE-754 if necessary
                # For now, assume a 16-bit integer scaled (e.g., value * 100)
                raw = regs[0]
                pv = raw / 100.0
                return pv
            except CommunicationError as e:
                raise
        else:
            # simulator: slowly move pv towards sp
            now = time.time()
            last = self._sim_state["last_update"]
            if now - last > 1:
                diff = (self._sim_state["sp"] - self._sim_state["pv"]) * 0.05
                self._sim_state["pv"] += diff + random.uniform(-0.05, 0.05)
                self._sim_state["last_update"] = now
            return round(self._sim_state["pv"], 2)

    def read_sp(self) -> float:
        if self.mode == "serial":
            try:
                regs = self.client.read_holding_registers(REG_SP, count=1)
                raw = regs[0]
                return raw / 100.0
            except CommunicationError as e:
                raise
        else:
            return round(self._sim_state["sp"], 2)

    def read_output(self) -> bool:
        if self.mode == "serial":
            try:
                regs = self.client.read_holding_registers(REG_OUTPUT, count=1)
                raw = regs[0]
                return bool(raw)
            except CommunicationError as e:
                raise
        else:
            return bool(self._sim_state["output"])

    def write_sp(self, value: float) -> bool:
        # convert to register format: scale by 100 to integer
        val = int(round(value * 100))
        if self.mode == "serial":
            try:
                # write to remote setpoint address (REG_REMOTE_SP)
                return self.client.write_register(REG_REMOTE_SP, val)
            except CommunicationError as e:
                raise
        else:
            self._sim_state["sp"] = value
            return True