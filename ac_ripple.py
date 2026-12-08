import time
import matplotlib.pyplot as plt
import numpy as np
import serial

PORT = "COM5"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=1.0)
time.sleep(2)
ser.reset_input_buffer()

# Request one hardware-timed 200 ms burst from Arduino
ser.write(b"G")

times, volts = [], []
while True:
    line = ser.readline().decode("utf-8").strip()
    if line == "END":
        break
    if "," in line:
        try:
            t_str, v_str = line.split(",")
            times.append(float(t_str))
            volts.append(float(v_str))
        except ValueError:
            pass

ser.close()

times = np.array(times)
volts = np.array(volts)

v_avg = np.mean(volts)
v_max = np.percentile(volts, 98)
v_min = np.percentile(volts, 2)
v_pp = v_max - v_min
v_rms_ripple = v_pp / (2 * np.sqrt(3))
ripple_factor = (v_rms_ripple / v_avg) * 100.0

plt.style.use("default")
fig, ax = plt.subplots(figsize=(11, 5), dpi=130)

ax.plot(times, volts, color="#6F42C1", linewidth=2.2, marker="o", markersize=3.5, label="Measured DC Output")
ax.axhline(v_avg, color="#0D6EFD", linestyle="--", linewidth=1.6, label=f"Mean DC = {v_avg:.2f} V")
ax.axhline(v_max, color="#DC3545", linestyle=":", linewidth=1.4, label=f"Peak-to-Peak Ripple = {v_pp*1000:.0f} mV")
ax.axhline(v_min, color="#DC3545", linestyle=":", linewidth=1.4)

ax.set_title(
    f"Full-Bridge Rectifier: 20-Cycle AC Ripple Analysis (Ripple Factor = {ripple_factor:.2f}%)",
    fontsize=12.5,
    fontweight="bold",
)
ax.set_xlabel("Time (milliseconds)", fontsize=11)
ax.set_ylabel("DC Voltage (V)", fontsize=11)
ax.set_xlim(0, times[-1])
ax.set_ylim(v_min - 0.04, v_max + 0.06)
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="upper right", framealpha=0.95)

plt.tight_layout()
plt.savefig("ac_ripple_20cycles.png", dpi=300, bbox_inches="tight")
plt.show()
