import time
from machine import Pin, SoftI2C, UART
from ble_uart import BLEUART
from gps import GPS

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
    return tensao


ble = BLEUART()
gps = GPS(UART(2, baudrate=9600, rx=16, tx=17, rxbuf=2048, timeout=0))
print("Bluetooth pronto: conecte ao BioGlow e ative notificacoes TX.")

ultima_medicao = time.ticks_ms()
soma_tensoes = 0.0
quantidade_amostras = 0
numero_medicao = 0
while True:
    gps.atualizar()
    if time.ticks_diff(time.ticks_ms(), ultima_medicao) < 1000:
        time.sleep_ms(20)
        continue
    ultima_medicao = time.ticks_add(ultima_medicao, 1000)
    tensao = ler_tensao_a0()
    soma_tensoes += tensao
    quantidade_amostras += 1
    if quantidade_amostras < 10:
        continue

    tensao_media = soma_tensoes / quantidade_amostras
    ph = (-60*tensao_media + 317)/11
    soma_tensoes = 0.0
    quantidade_amostras = 0
    gps.atualizar()
    posicao = gps.posicao()
    # Contador curto para que cada linha caiba em uma notificacao BLE.
    numero_medicao = numero_medicao % 999 + 1
    prefixo = "#{} ".format(numero_medicao)
    # O pH e calculado sobre a media e enviado tambem por Bluetooth.
    print("Media de 10 amostras: {:.4f} V | pH: {:.4f}".format(tensao_media, ph))
    mensagens = [
        "V:{:.3f}".format(tensao_media),
        "pH:{:.2f}".format(ph),
    ]
    if posicao:
        mensagens.extend([
            "Lat:{:.6f}".format(posicao["lat"]),
            "Lon:{:.6f}".format(posicao["lon"]),
        ])
    else:
        mensagens.extend(["Lat:sem posicao", "Lon:sem posicao"])
    for mensagem in mensagens:
        mensagem = prefixo + mensagem
        print(mensagem)
        ble.enviar(mensagem)
