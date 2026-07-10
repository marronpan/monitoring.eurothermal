import os
from dotenv import load_dotenv

load_dotenv()  # loads .env from project root by default

class Settings:
    MODE = os.getenv("MODE", "simulator")  # "simulator" or "serial"
    SERIAL_PORT = os.getenv("SERIAL_PORT", "/dev/ttyUSB0")
    SERIAL_BAUDRATE = int(os.getenv("SERIAL_BAUDRATE", "9600"))
    MODBUS_UNIT_ID = int(os.getenv("MODBUS_UNIT_ID", "1"))
    POLL_INTERVAL = float(os.getenv("POLL_INTERVAL", "2.0"))  # seconds
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))

settings = Settings()