"""
Communication layer: thin wrapper around pymodbus serial client.
Provides connect/disconnect/read/write. Blocking API — intended to be called
from threadpool or sync contexts. For simplicity we use synchronous client.
"""
from pymodbus.client.sync import ModbusSerialClient
from pymodbus.constants import Defaults
import logging
from typing import Optional

logger = logging.getLogger("communication")

class CommunicationError(Exception):
    pass

class SerialModbusClient:
    def __init__(self, port: str, baudrate: int = 9600, unit: int = 1, timeout: float = 1.0):
        self.port = port
        self.baudrate = baudrate
        self.unit = unit
        self.timeout = timeout
        self.client: Optional[ModbusSerialClient] = None

    def connect(self) -> bool:
        logger.info("Connecting Modbus RTU on %s @%d", self.port, self.baudrate)
        self.client = ModbusSerialClient(method="rtu", port=self.port, baudrate=self.baudrate, timeout=self.timeout)
        ok = self.client.connect()
        if not ok:
            raise CommunicationError("Failed to open serial port %s" % self.port)
        logger.info("Connected to serial port")
        return True

    def close(self):
        if self.client:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None
            logger.info("Serial port closed")

    def read_holding_registers(self, address: int, count: int = 1):
        if not self.client:
            raise CommunicationError("Not connected")
        rr = self.client.read_holding_registers(address=address, count=count, unit=self.unit)
        if rr.isError():
            raise CommunicationError(f"Read error at {address}: {rr}")
        return rr.registers

    def write_register(self, address: int, value: int):
        if not self.client:
            raise CommunicationError("Not connected")
        wr = self.client.write_register(address=address, value=value, unit=self.unit)
        if wr.isError():
            raise CommunicationError(f"Write error at {address}: {wr}")
        return True