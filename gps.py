"""Leitura incremental de GGA com checksum e ultima posicao valida por 10 s."""

import time


class GPS:
    def __init__(self, uart):
        self.uart = uart
        self.buffer = b""
        self.fix = None
        self.instante = None

    @staticmethod
    def _coordenada(texto, hemisferio, limite):
        numero = float(texto)
        graus = int(numero // 100)
        minutos = numero - graus * 100
        resultado = graus + minutos / 60
        if not (0 <= minutos < 60 and 0 <= resultado <= limite):
            raise ValueError("Coordenada invalida")
        return -resultado if hemisferio in ("S", "W") else resultado

    def atualizar(self):
        dados = self.uart.read()
        if dados:
            self.alimentar(dados)

    def alimentar(self, dados):
        self.buffer += dados
        while b"\n" in self.buffer:
            linha, self.buffer = self.buffer.split(b"\n", 1)
            # Ressincroniza se a leitura comecou no meio de uma mensagem.
            linha = linha[linha.rfind(b"$"):].strip()
            self._interpretar(linha)
        if len(self.buffer) > 256:
            self.buffer = b""

    def _interpretar(self, linha):
        try:
            corpo, checksum = linha[1:].split(b"*")
            calculado = 0
            for byte in corpo:
                calculado ^= byte
            if not linha.startswith(b"$") or calculado != int(checksum, 16):
                return
            campos = corpo.decode("ascii").split(",")
            if campos[0] not in ("GPGGA", "GNGGA"):
                return
            if int(campos[6]) == 0:
                # Preserva o ultimo fix valido ate completar a janela de 10 s.
                return
            if campos[3] not in ("N", "S") or campos[5] not in ("E", "W"):
                return
            fix = {
                "utc": campos[1],
                "lat": self._coordenada(campos[2], campos[3], 90),
                "lon": self._coordenada(campos[4], campos[5], 180),
                "satelites": int(campos[7]),
                "hdop": float(campos[8]),
            }
            self.fix = fix
            self.instante = time.ticks_ms()
        except (ValueError, IndexError, UnicodeError):
            return

    def posicao(self):
        if self.fix is None or time.ticks_diff(time.ticks_ms(), self.instante) > 10000:
            return None
        return self.fix.copy()
