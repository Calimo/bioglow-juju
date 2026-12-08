"""Envia leituras pelo Nordic UART Service, sem bibliotecas externas."""

import bluetooth
import time


class BLEUART:
    def __init__(self):
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.connections = set()
        service = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
        tx = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
              bluetooth.FLAG_READ | bluetooth.FLAG_NOTIFY)
        rx = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
              bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE)
        ((self.tx, self.rx),) = self.ble.gatts_register_services(((service, (tx, rx)),))
        self.ble.gatts_set_buffer(self.tx, 20)
        # Flags + nome + UUID de 128 bits = 30 bytes (limite: 31).
        self.advertisement = b"\x02\x01\x06\x08\x09BioGlow\x11\x07" + bytes(service)
        self.ble.irq(self._event)
        self._advertise()

    def _advertise(self):
        self.ble.gap_advertise(250_000, adv_data=self.advertisement)

    def _event(self, event, data):
        if event == 1:  # Celular conectado.
            self.connections.add(data[0])
        elif event == 2:  # Desconectou: permite conectar novamente.
            self.connections.discard(data[0])
            self._advertise()

    def enviar(self, texto):
        dados = texto.encode("utf-8")
        # Cada chamada deve aparecer inteira no campo Value do celular.
        if len(dados) > 20:
            raise ValueError("Mensagem BLE deve ter ate 20 bytes")
        for inicio in range(0, len(dados), 20):
            pacote = dados[inicio:inicio + 20]
            self.ble.gatts_write(self.tx, pacote)
            for connection in tuple(self.connections):
                try:
                    self.ble.gatts_notify(connection, self.tx, pacote)
                except OSError:
                    # Uma desconexao ou fila cheia nao deve parar a medicao.
                    pass
            if self.connections:
                time.sleep_ms(30)
