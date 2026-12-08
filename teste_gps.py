from machine import UART
import time

gps = UART(2, baudrate=9600, rx=16, tx=17)

while True:
    if gps.any():
        print(gps.read())
    time.sleep_ms(100)