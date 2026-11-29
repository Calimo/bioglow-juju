from machine import Pin, SoftI2C
import time

i2c = SoftI2C(sda=Pin(21), scl=Pin(22), freq=10_000)

print("Scan:", [hex(d) for d in i2c.scan()])

i2c.writeto_mem(0x48, 0x01, b"\xC3\x83")
time.sleep_ms(20)

dados = i2c.readfrom_mem(0x48, 0x01, 2)
print("Config:", [hex(b) for b in dados])