import csv
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
import serial
import serial.tools.list_ports

import os
WRITE_API_KEY = os.environ.get("THINGSPEAK_WRITE_KEY", "")
THINGSPEAK_URL  = "https://api.thingspeak.com/update"
UPDATE_INTERVAL = 15

STATE_MAP = {
    "NORMAL": 0,
    "HIGH_ALERT": 1,
    "LOW_ALERT": 2,
}

def find_mbed_port():
    for p in serial.tools.list_ports.comports():
        if "mbed" in p.description.lower() or "usb serial" in p.description.lower():
            return p.device 
    return None

def upload_to_thingspeak(temp, low, high, state_code):
    params = urllib.parse.urlencode({
        "api_key": WRITE_API_KEY,
        "field1": temp,
        "field2": high,
        "field3": low,
        "field4": state_code,
    })
    url = f"{THINGSPEAK_URL}?{params}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.read().decode().strip()

def keyboard_command_loop(ser):
    print("Interactive Commands Ready: Type M (Mute), R (Reset), S (Status), H35.0, or L20.0 + Enter\n")
    while ser.is_open:
        try:
            cmd = input().strip()
            if cmd:
                if cmd.upper() in ("M", "R", "S"):
                    ser.write(cmd.encode())
                else:
                    ser.write((cmd + "\n").encode())
        except EOFError:
            break
        except Exception:
            pass

def main():
    if WRITE_API_KEY == "YOUR_WRITE_API_KEY":
        print("WARNING: Remember to paste your ThingSpeak Write API Key into WRITE_API_KEY!\n")

    port = find_mbed_port()
    if not port:
        print("Error: mbed LPC1768 COM port not found. Check your USB cable.")
        return

    print(f"Connected to LPC1768 on {port} @ 9600 baud")
    print(f"Streaming to ThingSpeak every {UPDATE_INTERVAL}s and logging to telemetry_log.csv...")

    pattern = re.compile(
        r"Temp:\s*([-\d.]+)\s*C\s*\|\s*Low:\s*([-\d.]+)\s*C\s*\|\s*High:\s*([-\d.]+)\s*C\s*\|\s*State:\s*(\w+)"
    )

    latest = None
    last_upload = 0.0

    with serial.Serial(port, 9600, timeout=1) as ser, open("telemetry_log.csv", "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Temp_C", "Low_C", "High_C", "State"])

        threading.Thread(target=keyboard_command_loop, args=(ser,), daemon=True).start()

        while True:
            line = ser.readline().decode(errors="ignore").strip()
            if not line:
                continue

            match = pattern.search(line)
            if match:
                t = float(match.group(1))
                lo = float(match.group(2))
                hi = float(match.group(3))
                state_str = match.group(4)
                latest = (t, lo, hi, state_str, STATE_MAP.get(state_str, 0))

                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                writer.writerow([ts, t, lo, hi, state_str])
                f.flush()
            else:
                # Print command acknowledgments from LPC1768 ([CMD], [IOT], [STATUS])
                print(line)

            now = time.time()
            if latest and (now - last_upload >= UPDATE_INTERVAL):
                t, lo, hi, state_str, state_code = latest
                try:
                    entry_id = upload_to_thingspeak(t, lo, hi, state_code)
                    if entry_id != "0":
                        print(f"[ThingSpeak Entry #{entry_id}] Temp={t:.1f}C | Low={lo:.1f}C | High={hi:.1f}C | State={state_str}")
                    else:
                        print("[ThingSpeak] Rate-limited (0 returned); retrying next cycle.")
                    last_upload = now
                except Exception as e:
                    print(f"[Cloud Upload Error] {e}")
                    last_upload = now

if __name__ == "__main__":
    main()