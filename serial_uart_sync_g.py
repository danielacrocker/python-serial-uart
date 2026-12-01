import serial
import struct
import queue

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation

import thread
import time

PORT = 'COM4'
BAUD = 115200

MAX_COLLECT_ELEMENTS = 10

PACKET_FORMAT = '<bHHHHHHHHHb'
PACKET_SIZE   = struct.calcsize(PACKET_FORMAT)  # 20 bytes
START_BYTE    =  0xAA

class CircularBuffer:

    def __init__ (self, size):
        self.size = size
        self.buffer = [None] * size
        self.start = 0
        self.count = 0

    def append(self, item):
        self.buffer[(self.start + self.count) % self.size] = item

        if self.count == self.size:
            self.start = (self.start + 1) % self.size
        else:
            self.count += 1

    def get(self):
        return [self.buffer[(self.start + i) % self.size] for i in range(self.count)]

    def getcount(self) -> int:
        return self.count

# allocate global circular buffers to hold sensor data
cbAccelX = CircularBuffer
cbAccelY = CircularBuffer
cbAccelZ = CircularBuffer

cbGyroX = CircularBuffer
cbGyroY = CircularBuffer
cbGyroZ = CircularBuffer

cbMagnX = CircularBuffer
cbMagnY = CircularBuffer
cbMagnZ = CircularBuffer

# thread for receive uart packets, parse packet to queues
def ReceiveUart():

    no_loops = 0

    try:
        while True:

            ser.reset_input_buffer()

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
            
            #cbAccelX.append(accel_x)
            # cbAccelY.append(accel_y)
            # cbAccelZ.append(accel_z)

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        ser.close()

# global queues
icm_queue_accel_x = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_accel_y = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_accel_z = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)

icm_queue_gyro_x = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_gyro_y = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_gyro_z = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)

icm_queue_magn_x = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_magn_y = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)
icm_queue_magn_z = queue.Queue(maxsize = MAX_COLLECT_ELEMENTS)

ser = serial.Serial(PORT, BAUD, timeout=1)
ser.reset_input_buffer()

ser.set_buffer_size(rx_size=12800, tx_size=12800)

threaduart = thread.Thread(target=ReceiveUart, daemon=True)
threaduart.start()
#threaduart.join()           # daemon thread

print(f"Listening on {PORT} for {PACKET_SIZE}-byte packets...")

# setup matplotlib for animation of accelx, accely, accelz

no_loops = 0

try:
    while True:

        #cntaccelx = int(cbAccelX.getcount)

        if cbAccelX.getcount == MAX_COLLECT_ELEMENTS:
        #if cbAccelX.getcount > 0:
            no_loops = no_loops + 1

            print(f"no_loops: {no_loops} ")

            x_range = list(range(MAX_COLLECT_ELEMENTS))

            y_accelx = []
            y_accely = []
            y_accelz = []

            for i in range(0,MAX_COLLECT_ELEMENTS):
                y_accelx.append( icm_queue_accel_x.get(i) )

            for i in range(0,MAX_COLLECT_ELEMENTS):
                y_accely.append( icm_queue_accel_y.get(i) )

            for i in range(0,MAX_COLLECT_ELEMENTS):
                y_accelz.append( icm_queue_accel_z.get(i) )

        time.sleep(2)

except KeyboardInterrupt:
    print("\nStopping...")
finally:
    ser.close()