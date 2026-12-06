import threading
from collections import deque
import serial
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

import struct

# --- Serial Configuration ---
SERIAL_PORT = 'COM4'      # Windows: 'COM3', Linux: '/dev/ttyUSB0', Mac: '/dev/cu.usbserial-...'
BAUD_RATE = 115200
MAX_POINTS = 100          # Number of data points visible on screen

PACKET_FORMAT = '<bHHHHHHHHHb'
PACKET_SIZE   = struct.calcsize(PACKET_FORMAT)  # 20 bytes
START_BYTE    =  0xAA

# Thread-safe ring buffer for live data
data_buffer = deque([0.0] * MAX_POINTS, maxlen=MAX_POINTS)
data_buffer_accel_y = deque([0.0] * MAX_POINTS, maxlen=MAX_POINTS)
data_buffer_accel_z = deque([0.0] * MAX_POINTS, maxlen=MAX_POINTS)


# Matplotlib config
MAX_Y = 70000

running = True

def read_uart():
    """Background thread to continuously read UART without blocking the GUI."""
    global running
    try:
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
            ser.reset_input_buffer()

            no_loops = 0

            while running:
                if ser.in_waiting > 0:
                    # line = ser.readline().decode('utf-8', errors='ignore').strip()
                    # if line:
                    #     try:
                    #         value = float(line)
                    #         data_buffer.append(value)
                    #     except ValueError:
                    #         pass  # Ignore malformed or partial lines

                    byte = ser.read(1)

                    if not byte or byte[0] != START_BYTE:
                            print("Not sync byte.")
                            continue

                    remaining_bytes = ser.read(PACKET_SIZE - 1)
                        
                    if len(remaining_bytes) != PACKET_SIZE - 1:
                            continue

                    raw_packet = byte + remaining_bytes

                    calculated_crc = 0
                    for b in raw_packet[:-1]:
                            calculated_crc ^= b

                    if calculated_crc != raw_packet[-1]:
                        print("Checksum mismatch! Dropping packet.")
                        continue

                    no_loops = no_loops + 1

                    print(f"no_loops: {no_loops} ")
                        
                    header, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z, magn_x, magn_y, magn_z, crc = struct.unpack(PACKET_FORMAT, raw_packet)

                    print(f"accel_x: {accel_x}")

                    value = float(accel_x)

                    data_buffer.append(value)

                    value = float(accel_y)

                    data_buffer_accel_y.append(value)                   

                    print(f"accel_y: {accel_y} value: {value}")

                    value = float(accel_z)

                    data_buffer_accel_z.append(value)                   

                    print(f"accel_z: {accel_z} value: {value}")

    except serial.SerialException as e:
        print(f"Serial error: {e}")
        running = False

# Start UART reader thread
uart_thread = threading.Thread(target=read_uart, daemon=True)
uart_thread.start()

# --- Set up Matplotlib Figure ---
fig, ax = plt.subplots()
x_data = list(range(MAX_POINTS))
line, = ax.plot(x_data, list(data_buffer), lw=2, color='red')
line_accely, = ax.plot(x_data, list(data_buffer_accel_y), lw=2, color='blue')
line_accelz, = ax.plot(x_data, list(data_buffer_accel_z), lw=2, color='green')

ax.set_xlim(0, MAX_POINTS - 1)
ax.set_ylim(-MAX_Y, MAX_Y)  # Set to your expected sensor range (e.g., 0-1023 for 10-bit ADC)
ax.set_title("Live UART Data")
ax.set_xlabel("Samples")
ax.set_ylabel("Value")
ax.grid(True, alpha=0.3)

def update(frame):
    """Updates the plot line with the latest buffer contents."""
    #plt.cla()   # clear axes
    line.set_ydata(list(data_buffer))
    line_accely.set_ydata(list(data_buffer_accel_y))
    line_accelz.set_ydata(list(data_buffer_accel_z))

    # plt.plot(x_data, list(data_buffer))
    # plt.plot(x_data, list(data_buffer_accel_y))

    #return line,
    return line, line_accely, line_accelz

# Refresh plot every 30ms (~33 FPS) using blitting for speed
ani = FuncAnimation(fig, update, interval=30, blit=True, cache_frame_data=False)

try:
    plt.show()
    input.pause()
finally:
    running = False