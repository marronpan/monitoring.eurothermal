ELAS - EuroCal Laboratory Automation System (MVP)

Cara cepat menjalankan (simulator mode, tanpa hardware):
1) Buat virtualenv dan install deps:
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt

2) Set environment:
   export MODE=simulator
   export POLL_INTERVAL=2.0
   export HOST=0.0.0.0
   export PORT=8000
   # atau buat file .env di project root dengan variabel di atas

3) Jalankan:
   uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

4) Buka browser ke http://localhost:8000
   Anda akan melihat dashboard; simulator akan mem-broadcast nilai PV/SP.

Menjalankan dengan Eurotherm lewat serial (real hardware):
- Pastikan device terhubung via USB-RS232 dan muncul COM port mis. /dev/ttyUSB0 atau COM4
- Set env:
   export MODE=serial
   export SERIAL_PORT=/dev/ttyUSB0   # atau COM4 on Windows
   export SERIAL_BAUDRATE=9600
   export MODBUS_UNIT_ID=1
- Jalankan uvicorn seperti di atas.

Catatan:
- Default register addresses di eurotherm.py perlu disesuaikan dengan dokumentasi Eurotherm 3216 Anda.
- Simulator berguna untuk pengembangan UI/API tanpa perangkat.
- Selanjutnya: tambah DB logging, autentikasi admin, export CSV, dan integrasi ESP32 (ESP32 akan berbicara ke API, bukan langsung ke Eurotherm).