# BioGlow Juju

Sistema de medição de pH com ESP32 e MicroPython. O projeto lê a saída analógica de um módulo PH-4502C por meio de um ADS1115, calcula a média da tensão, converte essa média em pH e associa a medição à última posição GPS válida. Os resultados são transmitidos por Bluetooth Low Energy (BLE) para um celular.

## Funcionamento

```text
Sonda de pH → PH-4502C → divisor de tensão → ADS1115 → ESP32 → BLE → celular
                                                        ↑
                                             GPS NEO-6M via UART
```

O programa realiza uma leitura de tensão a cada segundo. Após dez leituras, calcula a média e o pH e envia quatro notificações BLE separadas: tensão média, pH, latitude e longitude. O primeiro conjunto é enviado aproximadamente dez segundos após a inicialização dos periféricos.

O GPS é consultado continuamente entre as amostras. A posição associada ao conjunto é a última posição válida recebida nos dez segundos anteriores ao envio; não é uma média das posições durante a coleta.

## Componentes

| Componente | Função no projeto |
|---|---|
| ESP32 DevKit com módulo ESP32 clássico | Executa o MicroPython, controla os periféricos e transmite via BLE |
| Módulo PH-4502C DIYMORE | Condiciona o sinal da sonda e fornece a saída analógica PO |
| Sonda de pH com conector BNC | Eletrodo em contato com a solução |
| Módulo ADS1115 | Conversor analógico-digital de 16 bits, conectado por I2C |
| GPS GY-GPS6MV2 com NEO-6M | Fornece mensagens NMEA por UART |
| Antena externa do GPS | Recepção do sinal dos satélites |
| Dois resistores de 10 kΩ | Divisor de tensão entre PO e A0 |
| Pull-ups de I2C, aproximadamente 10 kΩ | Mantêm SDA/SCL em nível alto; verificar os resistores já existentes no módulo |
| Fonte de 5 V e alimentação regulada de 3,3 V | Alimentação dos módulos conforme as conexões abaixo |
| Jumpers, protoboard ou montagem soldada | Interligações |
| Cabo USB com dados | Transferência dos arquivos e acesso ao REPL |
| iPhone com nRF Connect | Recepção e inspeção das notificações BLE |

Na montagem usada durante o desenvolvimento, foi necessário acrescentar um pull-up de 10 kΩ entre SDA e 3,3 V. Antes de repetir essa alteração em outra placa, verifique os pull-ups existentes. Os resistores do divisor analógico e os pull-ups têm funções diferentes.

O diagrama de referência do ESP32 está em [docs/ESP32-DevKit-V1-Pinout-r0.1-CIRCUITSTATE-Electronics.pdf](docs/ESP32-DevKit-V1-Pinout-r0.1-CIRCUITSTATE-Electronics.pdf). Os números de pino utilizados no código são números **GPIO**, não posições físicas do conector.

## Conexões

Faça as alterações de ligação com o circuito desligado. Todos os módulos e fontes devem compartilhar GND.

### ADS1115 e ESP32

| ADS1115 | Conexão |
|---|---|
| VDD | 3,3 V |
| GND | GND comum |
| SDA | GPIO21 do ESP32 |
| SCL | GPIO22 do ESP32 |
| ADDR | GND, selecionando o endereço I2C `0x48` |
| A0 | Ponto central do divisor de tensão do PH-4502C |
| A1, A2, A3 e ALERT | Não utilizados |

SDA e SCL precisam de pull-ups para **3,3 V**. Não use pull-ups para 5 V nas linhas ligadas diretamente ao ESP32. Em repouso, com alimentação correta e sem comunicação, as linhas devem estar próximas de 3,3 V.

### PH-4502C e divisor de tensão

| PH-4502C | Conexão |
|---|---|
| V+ | Alimentação de 5 V |
| G / G | GND comum |
| PO | Resistor superior do divisor de tensão |
| DO | Não utilizado; saída de indicação de limite |
| TO | Não utilizado; sem conversão de temperatura implementada |
| BNC | Sonda de pH |

```text
PO do PH-4502C ──[10 kΩ]──┬── A0 do ADS1115
                          │
                       [10 kΩ]
                          │
                         GND
```

O divisor reduz a tensão pela metade: 5 V em PO correspondem aproximadamente a 2,5 V em A0. O código multiplica a leitura por dois para recuperar a tensão na saída do sensor. A tensão exibida e transmitida é essa tensão reconstruída de PO, e não a tensão reduzida em A0.

Com o ADS1115 alimentado em 3,3 V, as entradas analógicas devem permanecer entre GND e VDD. A seleção da escala ±4,096 V não autoriza aplicar mais de 3,3 V ao pino. Não conecte PO diretamente a A0 sem conferir e adequar a faixa do sinal.

O projeto não mede temperatura nem faz compensação térmica do pH. O pino TO não deve ser tratado como uma medição calibrada da temperatura da água sem identificar e validar seu circuito.

### GPS e ESP32

| GY-GPS6MV2 | Conexão |
|---|---|
| VCC | 5 V na entrada da placa GPS com regulador |
| GND | GND comum |
| TX | GPIO16, RX da UART2 do ESP32 |
| RX | GPIO17, TX da UART2; opcional para apenas receber localização |
| Conector de antena | Antena externa do GPS |

Os sinais UART são de 3,3 V. Não aplique 5 V em TX/RX. A alimentação de 5 V é para a entrada VCC da placa GY-GPS6MV2 com regulador, não para alimentar diretamente o componente NEO-6M sem essa placa.

O GPS opera a 9600 baud. Para obter a primeira posição, coloque a antena ao ar livre, com a face cerâmica voltada para o céu. Receber mensagens NMEA não significa que já exista uma posição válida.

### Alimentação

O ESP32 e o ADS1115 usam 3,3 V; o PH-4502C usa 5 V. A placa GPS é alimentada conforme a tabela acima. Dimensione a fonte considerando todos os módulos e os picos de consumo do rádio do ESP32.

Ao alimentar o ESP32 diretamente pelo 3V3, não conte com o VIN como uma saída de 5 V. Evite conectar simultaneamente a alimentação externa ao 3V3 e a alimentação USB sem verificar o circuito da sua placa. Para depurar somente pelo USB, desconecte antes a fonte externa do 3V3.

## Arquivos do projeto

| Arquivo | Responsabilidade |
|---|---|
| [main.py](main.py) | Inicialização, leitura do ADS1115, média de dez amostras, cálculo de pH e envio BLE |
| [gps.py](gps.py) | Parser incremental de GGA, validação de checksum, coordenadas e expiração da posição |
| [ble_uart.py](ble_uart.py) | Serviço Nordic UART Service, anúncio BioGlow e notificações BLE |
| [teste.py](teste.py) | Diagnóstico isolado de scan e configuração do ADS1115 |
| [teste_gps.py](teste_gps.py) | Exibição dos bytes NMEA recebidos pela UART |

Os programas usam módulos do MicroPython. Eles não executam diretamente no Python convencional do computador, que não possui os módulos `machine` e `bluetooth` usados pela placa.

## Como o código funciona

### `main.py`: aquisição e média

O barramento `SoftI2C` usa GPIO21/GPIO22 a 100 kHz. Na inicialização, o programa procura `0x48`; se não encontrar o ADS1115, gera uma exceção. Essa verificação ocorre antes de iniciar o BLE: uma falha no ADS impede o anúncio BioGlow.

As constantes `REG_CONVERSAO = 0x00` e `REG_CONFIG = 0x01` selecionam os registradores internos do ADS1115. A configuração `0xC383` define:

- Entrada A0 em relação ao GND.
- Escala de ±4,096 V.
- Conversão única, iniciada pela escrita da configuração.
- Taxa de 128 amostras por segundo no conversor.
- Comparador desativado.

A taxa interna de 128 SPS determina a duração da conversão; o programa solicita apenas uma conversão por segundo. Após iniciar a conversão, consulta o bit OS:

```python
bit7 = estado[0] >> 7
```

O primeiro byte contém a parte mais significativa do registrador. Deslocá-lo sete posições extrai o bit que indica se o conversor terminou. Se a espera ultrapassar 100 ms, o programa gera um erro com a configuração enviada e a recebida.

O resultado de dois bytes é interpretado como um inteiro com sinal de 16 bits. Como `int.from_bytes()` é usado sem sinal, o código ajusta valores a partir de 32768 subtraindo 65536, recuperando o formato complemento de dois.

```python
tensao = 2 * (valor * 4.096 / 32768)
```

O fator `4.096 / 32768` converte a leitura em volts na escala selecionada. O fator `2` corrige o divisor de resistores iguais.

O laço mantém o GPS atualizado e usa `ticks_ms()`, `ticks_diff()` e `ticks_add()` para programar as amostras a cada 1000 ms. A soma é dividida por dez e zerada após cada conjunto, sem média móvel sobreposta. Os intervalos são aproximados e dependem do tempo de execução; não se trata de aquisição em tempo real estrito.

### Calibração do pH

A fórmula atualmente programada é:

```python
ph = (-60 * tensao_media + 317) / 11
```

Ela é uma calibração linear específica do projeto. Não é uma equação universal do PH-4502C e precisa ser verificada com soluções tampão de pH conhecido. O repositório não registra os pontos experimentais que originaram esses coeficientes.

Para recalibrar com dois pontos `(V1, pH1)` e `(V2, pH2)`:

```text
a = (pH2 - pH1) / (V2 - V1)
b = pH1 - a × V1
pH = a × tensão_média + b
```

Use a mesma tensão reconstruída de PO tanto na calibração quanto no uso. Mudanças no divisor, ganho do ADS1115, potenciômetro do módulo ou sonda podem exigir nova calibração. Valores fora da faixa física esperada não são limitados pelo código; devem ser investigados, não considerados automaticamente válidos.

### `gps.py`: localização

A classe `GPS` recebe a UART2 configurada com buffer de 2048 bytes e leitura não bloqueante. Seus métodos são:

| Método | Função |
|---|---|
| `atualizar()` | Lê os bytes disponíveis na UART e os entrega ao parser |
| `alimentar(dados)` | Junta fragmentos até encontrar uma linha completa e limita fragmentos pendentes a 256 bytes |
| `_interpretar(linha)` | Confere o checksum XOR e interpreta mensagens GPGGA/GNGGA |
| `_coordenada(...)` | Converte graus e minutos NMEA para graus decimais, com sinal negativo para Sul/Oeste |
| `posicao()` | Retorna uma cópia da última posição válida, ou `None` quando ausente ou com mais de 10 segundos |

O parser aceita GGA com indicador de qualidade diferente de zero. Armazena latitude, longitude, horário UTC, número de satélites e HDOP. Apenas latitude e longitude são transmitidas na versão atual. Não há filtro adicional por HDOP ou número de satélites.

Uma mensagem sem fix não apaga imediatamente a posição anterior: ela continua disponível até expirar. A idade é contada desde o processamento local da mensagem, não calculada pelo horário UTC do GPS. O código não interpreta RMC nem registra a data da medição.

### `ble_uart.py`: Bluetooth

O dispositivo anuncia o nome **BioGlow** a cada 250 ms e fornece o Nordic UART Service:

| Elemento | UUID |
|---|---|
| Serviço | `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` |
| TX, leitura e notificações | `6E400003-B5A3-F393-E0A9-E50E24DCCA9E` |
| RX, escrita | `6E400002-B5A3-F393-E0A9-E50E24DCCA9E` |

`TX` é a transmissão do ESP32 para o celular. A característica RX existe, mas não há comandos de controle implementados. A classe acompanha conexões e reinicia o anúncio após uma desconexão.

Cada chamada de `enviar()` aceita no máximo 20 bytes UTF-8, escreve o valor TX e tenta notificar os celulares conectados. Há uma pausa de 30 ms entre envios quando existe conexão. Erros de notificação são ignorados para não interromper a aquisição; não há confirmação pela aplicação, retransmissão ou armazenamento de mensagens perdidas.

## Formato das medições

A cada aproximadamente dez segundos, chegam quatro notificações, uma por campo:

```text
#12 V:4.025
#12 pH:6.86
#12 Lat:-23.611720
#12 Lon:-46.680155
```

O exemplo é ilustrativo. `V` é a média de dez leituras da tensão de PO, corrigida pelo divisor. Todas as linhas com `#12` pertencem ao mesmo conjunto. O contador vai de 1 a 999 e volta a 1; também reinicia quando o programa reinicia, portanto não é um identificador permanente.

Sem localização válida recente:

```text
#13 V:4.025
#13 pH:6.86
#13 Lat:sem posicao
#13 Lon:sem posicao
```

Não são enviados HDOP, satélites ou horário nessa versão. A precisão de seis casas decimais na formatação das coordenadas não garante precisão equivalente do GPS.

## Preparação e instalação

O projeto foi desenvolvido com **MicroPython 1.29.0 no ESP32**. É necessário ter firmware MicroPython com suporte a BLE já instalado. No computador, prepare o ambiente:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install mpremote
```

Opcionalmente, instale os stubs para auxílio do editor:

```bash
python -m pip install micropython-esp32-stubs
```

Os stubs não são drivers e não precisam ser copiados para o ESP32. O caminho configurado no editor deve corresponder à versão de Python do ambiente local.

Conecte a placa pelo USB e transfira os três arquivos de execução:

```bash
mpremote fs cp gps.py :gps.py
mpremote fs cp ble_uart.py :ble_uart.py
mpremote fs cp main.py :main.py
mpremote repl
```

No REPL, pressione **Ctrl+C** e depois **Ctrl+D** para reiniciar e executar `main.py`. Copiar um arquivo não equivale a executá-lo. Para sair do terminal mpremote, use **Ctrl+]**.

Se houver várias placas, selecione a porta explicitamente, substituindo pelo endereço correto:

```bash
mpremote connect /dev/cu.usbserial-0001 repl
```

No console, o esperado na inicialização é:

```text
Dispositivos I2C: ['0x48']
Bluetooth pronto: conecte ao BioGlow e ative notificacoes TX.
```

## Receber no iPhone

1. Instale o nRF Connect for Mobile e permita acesso ao Bluetooth.
2. Na busca dentro do aplicativo, encontre **BioGlow** e conecte.
3. Abra o serviço Nordic UART Service, começando em `6E400001`.
4. Ative notificações na característica TX, começando em `6E400003`.
5. Selecione apresentação UTF-8/texto, quando disponível.
6. Consulte o log de notificações para ver todos os campos na ordem recebida.

O campo Value apresenta o último campo recebido, não uma tabela persistente com toda a medição. Cada linha é uma notificação completa, mas as quatro linhas não chegam como um pacote único. Aguarde o próximo conjunto se conectar no meio de um envio.

## Testes isolados

### ADS1115

```bash
mpremote run teste.py
```

Esse script usa I2C a 10 kHz, procura dispositivos, escreve `0xC383`, espera 20 ms e lê o registrador de configuração. O resultado esperado para o circuito deste projeto é:

```text
Scan: ['0x48']
Config: ['0xc3', '0x83']
```

### GPS

```bash
mpremote run teste_gps.py
```

Mostra os bytes recebidos a 9600 baud. O prefixo `b'...'` indica bytes, e uma sentença pode vir dividida entre leituras. Mensagens GGA com qualidade zero indicam ausência de posição; RMC com status `V` também indica posição inválida. No programa principal, os fragmentos são reunidos pelo parser.

Os scripts são diagnósticos de hardware e não uma suíte automatizada. O funcionamento completo precisa ser verificado com os sensores e o celular conectados.

## Diagnóstico de problemas

| Sintoma | Verificações |
|---|---|
| BioGlow não aparece | Alimentação, execução de `main.py` e erros no ADS1115 antes da inicialização BLE |
| ADS1115 não encontrado | VDD, GND comum, GPIO21/22, ADDR no GND, soldas e jumpers |
| Scan mostra dezenas de endereços | Suspeitar de SDA presa em nível baixo, mau contato ou pull-ups; a lista não confirma vários dispositivos reais |
| Configuração lida como `0x0000` ou timeout | Conferir comunicação e níveis elétricos antes de aumentar o timeout |
| SDA/SCL baixas em repouso | Medir com o programa parado; desligar antes de isolar o módulo e conferir os pull-ups |
| Resistências suspeitas | Medir resistência somente com todas as fontes desligadas |
| GPS sem posição | Antena conectada, visão do céu, alimentação e tempo de aquisição |
| Coordenadas antigas somem | Comportamento esperado depois de 10 segundos sem fix válido novo |
| Notificações ausentes | Conexão pelo aplicativo, Notify habilitado na TX e espera pelo próximo período de 10 segundos |
| pH incoerente | Conferir divisor, fator 2, calibração, estabilização da sonda e tensão real de PO |

## Limitações atuais

- Não há armazenamento de histórico, envio pela internet ou aplicativo próprio.
- Não há compensação de temperatura nem leitura de TO/DO.
- A média reduz variação entre amostras, mas não corrige erros de calibração.
- Não há autenticação ou pareamento BLE obrigatório implementado.
- As quatro notificações não têm confirmação de recebimento nem retransmissão.
- Erros de aquisição do ADS1115 interrompem o programa; não há recuperação automática.
- A posição válida pode ter qualidade baixa: HDOP é interpretado, mas não usado como filtro.

## Referências

- [Datasheet do ADS1115 — Texas Instruments](https://www.ti.com/lit/ds/symlink/ads1115.pdf).
- [MicroPython: interface I2C](https://docs.micropython.org/en/latest/library/machine.I2C.html).
- [MicroPython: mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html).
- [Exemplo oficial de periférico BLE UART do MicroPython](https://github.com/micropython/micropython/blob/master/examples/bluetooth/ble_simple_peripheral.py).
- [NEO-6: datasheet do fabricante](https://content.u-blox.com/sites/default/files/products/documents/NEO-6_DataSheet_%28GPS.G6-HW-09005%29.pdf).
- [PH-4502C — página da DIYMORE](https://www.diymore.cc/products/diymore-liquid-ph-value-detection-detect-sensor-module-monitoring-control-for-arduino-m).
- [nRF Connect for Mobile](https://www.nordicsemi.com/Products/Development-tools/nRF-Connect-for-mobile).
