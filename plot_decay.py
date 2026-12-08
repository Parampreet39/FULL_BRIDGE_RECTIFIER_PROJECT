import time
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np
import serial

PORT = "COM5"
BAUD = 115200
V_PEAK = 16.7  # Your measured peak DC voltage
MAINS_FREQ = 50  # 50 Hz AC mains (produces 100 Hz full-wave pulses)

ser = serial.Serial(PORT, BAUD, timeout=0.1)
time.sleep(2)
ser.reset_input_buffer()

times, real_voltages = [], []
start_time = time.time()

plt.style.use("default")
fig, ax = plt.subplots(figsize=(10, 5), dpi=120)

# Theoretical unsmoothed 100 Hz full-wave rectified sine wave (dashed orange)
(line_unsmoothed,) = ax.plot(
    [],
    [],
    color="#FF6B35",
    linestyle="--",
    linewidth=1.5,
    alpha=0.75,
    label="Without Capacitor (Theoretical 100 Hz Pulsating DC)",
)

# Your live Arduino reading with capacitor (solid blue)
(line_smoothed,) = ax.plot(
    [],
    [],
    color="#0052CC",
    linewidth=2.4,
    label="With Capacitor (Live Arduino Measurement)",
)

ax.set_title(
    "Full-Bridge Rectifier Output: With vs. Without Filter Capacitor",
    fontsize=13,
    fontweight="bold",
)
ax.set_xlabel("Time (seconds)", fontsize=11)
ax.set_ylabel("DC Voltage (V)", fontsize=11)
ax.set_ylim(-0.5, 19.5)
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="lower right", framealpha=0.95)


def update(frame):
    while ser.in_waiting:
        try:
            val = float(ser.readline().decode("utf-8").strip())
            t = time.time() - start_time
            times.append(t)
            real_voltages.append(val)
        except ValueError:
            pass

    if times:
        # Show a tight 0.15-second window so individual 100 Hz waves are clearly visible
        t_end = times[-1]
        t_start = max(0, t_end - 0.15)
        ax.set_xlim(t_start, t_start + 0.15)

        # Generate high-resolution 100 Hz arches across the visible window
        t_wave = np.linspace(t_start, t_start + 0.15, 600)
        v_wave = V_PEAK * np.abs(np.sin(np.pi * MAINS_FREQ * t_wave))

        line_unsmoothed.set_data(t_wave, v_wave)
        line_smoothed.set_data(times, real_voltages)

    return line_unsmoothed, line_smoothed


ani = animation.FuncAnimation(fig, update, interval=30, blit=False)
plt.tight_layout()
plt.show()
ser.close()
