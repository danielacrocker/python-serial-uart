import serial
import struct
import queue

import matplotlib.pyplot as plt
import numpy as np
import matplotlib.animation as animation

import threading
import time

PORT = 'COM4'
BAUD = 115200

MAX_COLLECT_ELEMENTS = 10

PACKET_FORMAT = '<bHHHHHHHHHb'
PACKET_SIZE   = struct.calcsize(PACKET_FORMAT)  # 20 bytes
START_BYTE    =  0xAA

lock = threading.Lock()


class CircularBuffer:

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = [None] * capacity
        self.head = 0
        self.tail = 0
        self.size = 0

    def enqueue(self, item):
        with lock:
            self.buffer[self.tail] = item
            self.tail = (self.tail + 1) % self.capacity

            if self.capacity == self.size:
                self.head = (self.head + 1) % self.capacity # Overwrite oldest
            else:
                self.size += 1

    def dequeue(self):
        with lock:
            """Remove and return the oldest item"""
            if self.size == 0:
                raise IndexError("Buffer is empty")

            item = self.buffer[self.head]
            self.buffer[self.head] = None
            self.head = (self.head + 1) % self.capacity
            self.size -= 1
        return item

    def get_items(self) -> list:
        """Return items in order from oldest to newest."""
        with lock:
            return [
                self.buffer[(self.head + i) % self.capacity]

                for i in range(self.size)
            ]

    def get_count(self):
        with lock:
            return self.size

list_accelx = []  # global
list_accely = []  # global
list_accelz = []  # global

# allocate global circular buffers to hold sensor data
cbAccelX = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbAccelY = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbAccelZ = CircularBuffer(MAX_COLLECT_ELEMENTS)

cbGyroX = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbGyroY = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbGyroZ = CircularBuffer(MAX_COLLECT_ELEMENTS)

cbMagnX = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbMagnY = CircularBuffer(MAX_COLLECT_ELEMENTS)
cbMagnZ = CircularBuffer(MAX_COLLECT_ELEMENTS)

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

            list_accelx.append({accel_x})
            list_accely.append({accel_y})
            list_accelz.append({accel_z})

            #with lock:
            #    cbAccelX.enqueue(accel_x)
            #   cbAccelY.enqueue(accel_y)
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

threaduart = threading.Thread(target=ReceiveUart, daemon=True)
threaduart.start()
#threaduart.join()           # daemon thread

print(f"Listening on {PORT} for {PACKET_SIZE}-byte packets...")

# setup matplotlib for animation of accelx, accely, accelz

############### matplotlib *******************

fix, ax = plt.subplots()

################ M A I N **********************

no_loops = 0

try:
    while True:

        if len(list_accelx) <= MAX_COLLECT_ELEMENTS:

            no_loops = no_loops + 1

            print(f"list_accelx.count >= 1, no_loops: {no_loops} ")

            # elements from list to circular buffers

            for i in range(0, len(list_accelx)):               
                #icm_queue_accel_x.put_nowait(list_accelx[i])
                cbAccelX.enqueue(list_accelx[i])

            list_accelx = []        # clear input buffer

            for i in range(0, len(list_accely)):               
                #icm_queue_accel_x.put_nowait(list_accelx[i])
                cbAccelY.enqueue(list_accely[i])

            print(f"\nlist_accely: {list_accely}\n")

            list_accely = []        # clear input buffer

            for i in range(0, len(list_accelz)):               
                #icm_queue_accel_x.put_nowait(list_accelx[i])
                cbAccelZ.enqueue(list_accelz[i])

            print(f"\nlist_accelz: {list_accelz}\n")

            list_accelz = []        # clear input buffer

        else:
            print(f" MAX_COLLECT_ELEMENTS: {cbAccelX.get_count()}")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nStopping...")
finally:
    ser.close()