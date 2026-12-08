from collections import deque
import time
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import serial

PORT = "COM5"
BAUD = 115200

PRE_TRIGGER_SEC = 0.3  # Seconds of 0V baseline before plugging in
POST_TRIGGER_SEC = 1.2  # Seconds to record after plugging in
TRIGGER_VOLTAGE = 0.8  # Triggers the instant voltage rises above 0.8V

ser = serial.Serial(PORT, BAUD, timeout=0.05)
time.sleep(2)
ser.reset_input_buffer()

pre_buffer = deque(maxlen=150)
rec_times, rec_volts = [], []

state = "ARMED"
t_zero = None

plt.style.use("default")
fig, ax = plt.subplots(figsize=(10, 5), dpi=130)
(line,) = ax.plot([], [], color="#198754", linewidth=2.5, label="Capacitor Voltage")

ax.set_title(
    "Full-Bridge Rectifier: Capacitor Charging Curve (Power-On Transient)",
    fontsize=13,
    fontweight="bold",
)
ax.set_xlabel("Time (seconds)", fontsize=11)
ax.set_ylabel("DC Voltage (V)", fontsize=11)
ax.set_xlim(-PRE_TRIGGER_SEC, POST_TRIGGER_SEC)
ax.set_ylim(-0.5, 19)
ax.axvline(0, color="#0D6EFD", linestyle="--", alpha=0.6, label="Power Connected (t = 0s)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="lower right")

print("Ready at 0V — plug in the transformer whenever ready.")


def update(frame):
    global state, t_zero

    if state == "DONE":
        return (line,)

    while ser.in_waiting:
        try:
            val = float(ser.readline().decode("utf-8").strip())
            now = time.time()

            if state == "ARMED":
                pre_buffer.append((now, val))
                if val > TRIGGER_VOLTAGE:
                    state = "TRIGGERED"
                    t_zero = now
                    for t_buf, v_buf in pre_buffer:
                        rec_times.append(t_buf - t_zero)
                        rec_volts.append(v_buf)
                    print("Power detected! Recording charging transient...")

            elif state == "TRIGGERED":
                elapsed = now - t_zero
                rec_times.append(elapsed)
                rec_volts.append(val)

                if elapsed >= POST_TRIGGER_SEC:
                    state = "DONE"
                    # Find 63.2% charging point (1τ_charge)
                    v_max = max(rec_volts)
                    v_tau = v_max * 0.632
                    tau_idx = min(
                        range(len(rec_volts)),
                        key=lambda i: abs(rec_volts[i] - v_tau) if rec_times[i] >= 0 else 999,
                    )
                    t_tau = rec_times[tau_idx]

                    ax.plot(t_tau, rec_volts[tau_idx], "ro", markersize=7)
                    ax.annotate(
                        f"63.2% Charge = {t_tau*1000:.0f} ms ({rec_volts[tau_idx]:.1f}V)",
                        xy=(t_tau, rec_volts[tau_idx]),
                        xytext=(t_tau + 0.25, rec_volts[tau_idx] - 3.0),
                        arrowprops=dict(arrowstyle="->", color="red", lw=1.5),
                        fontsize=10,
                        fontweight="bold",
                        color="red",
                    )

                    plt.tight_layout()
                    plt.savefig("capacitor_charging_clean.png", dpi=300, bbox_inches="tight")
                    print("Saved clean lab graph as capacitor_charging_clean.png")
                    break

        except ValueError:
            pass

    if state == "ARMED" and pre_buffer:
        latest_t = pre_buffer[-1][0]
        line.set_data([t - latest_t for t, _ in pre_buffer], [v for _, v in pre_buffer])
    elif state in ("TRIGGERED", "DONE"):
        line.set_data(rec_times, rec_volts)

    return (line,)


ani = animation.FuncAnimation(fig, update, interval=15, blit=False)
plt.tight_layout()
plt.show()
ser.close()

