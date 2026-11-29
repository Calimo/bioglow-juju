import time
from machine import Pin, SoftI2C

# Pinos para ESP32 comum. Ajuste conforme sua placa.
i2c = SoftI2C(
    sda=Pin(21),
    scl=Pin(22),
    freq=100_000,
)

ENDERECO = 0x48
REG_CONVERSAO = 0x00
REG_CONFIG = 0x01

dispositivos = i2c.scan()
print("Dispositivos I2C:", [hex(d) for d in dispositivos])

if ENDERECO not in dispositivos:
    raise RuntimeError("ADS1115 nao encontrado. Confira a ligacao.")


def ler_tensao_a0():
    # ADS1115:
    # - inicia uma conversao
    # - mede A0 em relacao ao GND
    # - escala de ±4,096 V
    # - modo de conversao unica
    # - 128 amostras por segundo
    # - comparador desativado
    config = 0xC383

    i2c.writeto_mem(
        ENDERECO,
        REG_CONFIG,
        config.to_bytes(2, "big"),
    )

    # Espera a conversao terminar, com limite de tempo.
    inicio = time.ticks_ms()

    while True:
        estado = i2c.readfrom_mem(ENDERECO, REG_CONFIG, 2)

        bit7 = estado[0] >> 7

        if bit7 == 1:
            break

        if time.ticks_diff(time.ticks_ms(), inicio) > 100:
            config_lida = int.from_bytes(estado, "big")
            raise RuntimeError(
                "Tempo limite na conversao: config enviada=0x{:04X}, "
                "config lida=0x{:04X}, OS={}".format(config, config_lida, bit7)
            )

        time.sleep_ms(1)

    dados = i2c.readfrom_mem(ENDERECO, REG_CONVERSAO, 2)
    valor = int.from_bytes(dados, "big")

    # O resultado e um inteiro de 16 bits com sinal.
    if valor >= 32768:
        valor -= 65536

    tensao = 2*(valor * 4.096 / 32768)
    return valor, tensao


while True:
    valor, tensao = ler_tensao_a0()
    print("ADC: {} | Tensao: {:.4f} V".format(valor, tensao))
    time.sleep_ms(500)
