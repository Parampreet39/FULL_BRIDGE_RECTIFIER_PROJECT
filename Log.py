from collections import deque
import time
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np
import serial

PORT = "COM5"
BAUD = 115200

PRE_TRIGGER_SEC = 1.5
POST_TRIGGER_SEC = 8.0
TRIGGER_VOLTAGE = 16.0

ser = serial.Serial(PORT, BAUD, timeout=0.1)
time.sleep(2)
ser.reset_input_buffer()

pre_buffer = deque(maxlen=100)
rec_times, rec_volts = [], []

state = "WAITING_FOR_POWER"
t_zero = None

plt.style.use("default")
fig, ax = plt.subplots(figsize=(10, 5), dpi=130)
(line_data,) = ax.plot([], [], color="#0052CC", linewidth=2.4, label="Measured ln(V)")

ax.set_title(
    "Semi-Log Linearization of RC Capacitor Discharge: ln(V) vs. Time",
    fontsize=12.5,
    fontweight="bold",
)
ax.set_xlabel("Time Relative to Power Disconnected (seconds)", fontsize=11)
ax.set_ylabel("Natural Log of Voltage, ln(V)", fontsize=11)
ax.set_xlim(-PRE_TRIGGER_SEC, POST_TRIGGER_SEC)
ax.set_ylim(0, 3.2)
ax.axvline(0, color="#6C757D", linestyle=":", alpha=0.7, label="Power Disconnected (t = 0s)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="upper right")

print("Waiting for ~16.7V (plug in transformer if unplugged)...")


def update(frame):
    global state, t_zero

    if state == "DONE":
        return (line_data,)

    while ser.in_waiting:
        try:
            val = float(ser.readline().decode("utf-8").strip())
            now = time.time()

            if state == "WAITING_FOR_POWER":
                pre_buffer.append((now, max(val, 0.1)))
                if val > 16.2:
                    state = "ARMED"
                    print("Armed at ~16.7V — unplug transformer whenever ready!")

            elif state == "ARMED":
                pre_buffer.append((now, max(val, 0.1)))
                if val < TRIGGER_VOLTAGE:
                    state = "TRIGGERED"
                    t_zero = now
                    for t_buf, v_buf in pre_buffer:
                        rec_times.append(t_buf - t_zero)
                        rec_volts.append(v_buf)
                    print("Recording 8-second discharge...")

            elif state == "TRIGGERED":
                elapsed = now - t_zero
                rec_times.append(elapsed)
                rec_volts.append(max(val, 0.1))

                if elapsed >= POST_TRIGGER_SEC:
                    state = "DONE"
                    t_arr = np.array(rec_times)
                    v_arr = np.array(rec_volts)
                    ln_v = np.log(v_arr)

                    # Linear fit on the steep active LED discharge (0.05s to where V > 3.5V)
                    active_mask = (t_arr >= 0.05) & (v_arr > 3.5)
                    if np.sum(active_mask) > 5:
                        slope, intercept = np.polyfit(t_arr[active_mask], ln_v[active_mask], 1)
                        tau_calc = -1.0 / slope

                        t_fit = np.linspace(0, t_arr[active_mask][-1] + 0.4, 100)
                        ln_fit = slope * t_fit + intercept

                        ax.plot(
                            t_fit,
                            ln_fit,
                            color="#DC3545",
                            linestyle="--",
                            linewidth=2.0,
                            label=f"Linear Fit (Slope = {slope:.2f} s⁻¹, τ = {tau_calc:.2f} s)",
                        )

                        ax.axhline(
                            np.log(3.1),
                            color="#198754",
                            linestyle=":",
                            linewidth=1.4,
                            label="LED Cutoff Knee (~3.1V → ln(V) ≈ 1.13)",
                        )
                        ax.legend(loc="upper right", framealpha=0.95)

                    plt.tight_layout()
                    plt.savefig("capacitor_semilog_clean.png", dpi=300, bbox_inches="tight")
                    print("Saved clean semi-log graph as capacitor_semilog_clean.png")
                    break

        except ValueError:
            pass

    # Draw live data continuously even before unplugging!
    if state in ("WAITING_FOR_POWER", "ARMED") and pre_buffer:
        latest_t = pre_buffer[-1][0]
        t_live = [t - latest_t for t, _ in pre_buffer]
        ln_live = [np.log(v) for _, v in pre_buffer]
        line_data.set_data(t_live, ln_live)
    elif state in ("TRIGGERED", "DONE") and rec_times:
        line_data.set_data(rec_times, np.log(rec_volts))

    return (line_data,)


ani = animation.FuncAnimation(fig, update, interval=25, blit=False)
plt.tight_layout()
plt.show()
ser.close()
