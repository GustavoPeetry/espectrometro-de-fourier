"""Espectrômetro X98 Pro V3 — 19 colunas físicas, espectro por energia.

Instalação (Windows): python -m pip install -r dependencias.txt

Exemplos:
  python -m codigo.espectrometro_x98_v3 --teste
  python -m codigo.espectrometro_x98_v3 --demonstracao
  python -m codigo.espectrometro_x98_v3 --listar-audio
  python -m codigo.espectrometro_x98_v3 --sem-teclado
  python -m codigo.espectrometro_x98_v3 --perfil rapido --fft 4096
  python -m codigo.espectrometro_x98_v3 --perfil preciso --fft 8192 --cor arco-iris
  python -m codigo.espectrometro_x98_v3 --cor fixa --rgb 00A0FF

Interface HID validada: 3151:5002, interface 2, usage_page FFFF, usage 2.
O modo 22 usa 0x07 para selecionar o efeito e 0x0D para transmitir alturas de 0 a 6.
A V3 envia 19 alturas e preenche o restante do relatorio com zeros.
Nao envia 0x0C nem altera firmware; 0x07 pode persistir preferencias.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass

import numpy as np

VID, PID, DEVICE_ID = 0x3151, 0x5002, 2934
COLUNAS_FISICAS, COLUNAS_PROTOCOLO, ALTURA_MAX = 19, 21, 6
INTERFACE, USAGE_PAGE, USAGE = 2, 0xFFFF, 2


@dataclass(frozen=True)
class Perfil:
    ataque: float
    queda: float
    dinamica_db: float
    decaimento_referencia: float


PERFIS = {
    'preciso': Perfil(0.045, 0.160, 38.0, 3.0),
    'rapido': Perfil(0.018, 0.105, 34.0, 2.0),
    'suave': Perfil(0.085, 0.270, 42.0, 4.0),
}


def checksum(dados):
    return (255 - (sum(dados) & 255)) & 255


def feature(dados):
    if len(dados) > 64 or any(not 0 <= int(x) <= 255 for x in dados):
        raise ValueError('Dados inválidos para o relatório HID')
    return bytes([0] + list(dados) + [0] * (64 - len(dados)))


def escrever(dev, dados):
    pkt = feature(dados)
    n = dev.send_feature_report(pkt)
    if n != 65:
        raise RuntimeError(f'Envio HID incompleto ({n} de 65 bytes)')


def comando_alturas(alturas):
    valores = np.asarray(alturas, dtype=np.int32)
    if valores.shape != (COLUNAS_FISICAS,):
        raise ValueError('Esperadas 19 alturas (colunas 0 a 18)')
    if (valores < 0).any() or (valores > ALTURA_MAX).any():
        raise ValueError('Alturas devem ficar entre 0 e 6')
    cab = [0x0D, 0, 0, 0, 0, 0, 0]
    # V3 serializa 19 alturas e duas posicoes explicitas zeradas.
    return cab + [checksum(cab)] + valores.tolist() + [0, 0]


def comando_modo(cor, rgb):
    flag = 0 if cor in ('arco-iris', 'rainbow') else 4
    r, g, b = [max(0, min(250, int(v))) for v in rgb]
    base = [0x07, 22, 4, 4, flag, r, g, b]
    return base + [checksum(base)]


def parse_rgb(texto):
    s = texto.removeprefix('#')
    if len(s) != 6 or any(c not in '0123456789abcdefABCDEF' for c in s):
        raise argparse.ArgumentTypeError('Use seis hexadecimais, por exemplo 00A0FF')
    return tuple(int(s[i:i+2], 16) for i in (0, 2, 4))


def conectar():
    import hid
    dispositivos = [d for d in hid.enumerate(VID, PID)
                    if d.get('interface_number') == INTERFACE
                    and d.get('usage_page') == USAGE_PAGE
                    and d.get('usage') == USAGE]
    if len(dispositivos) != 1:
        raise RuntimeError(f'Interface HID X98 Pro ausente/ambigua ({len(dispositivos)} encontradas). '
                           'Use o cabo USB e feche o aplicativo do fabricante.')
    dev = hid.device()
    dev.open_path(dispositivos[0]['path'])
    return dev


def consulta(dev, opcode):
    req = [opcode, 0, 0, 0, 0, 0, 0]
    escrever(dev, req + [checksum(req)])
    time.sleep(0.10)
    resposta = list(dev.get_feature_report(0, 65))
    if resposta and resposta[0] == 0:
        resposta = resposta[1:]
    if len(resposta) < 9 or resposta[0] != opcode:
        raise RuntimeError(f'Resposta inválida ao comando {opcode:#x}: {resposta[:12]}')
    return resposta


def conectar_verificado():
    dev = conectar()
    try:
        resp = consulta(dev, 0x8F)
        id_atual = int.from_bytes(bytes(resp[1:5]), 'little')
        if id_atual != DEVICE_ID:
            raise RuntimeError(f'O identificador {id_atual} não corresponde ao X98 Pro')
        config = consulta(dev, 0x87)[1:8]
        print(f'[HID] Dispositivo {id_atual} com configuração original {config}')
        return dev, config
    except Exception:
        dev.close()
        raise


class AnaliseEspectral:
    """STFT causal e 19 bandas de energia (RMS espectral) logaritmicas.

    A energia de canais e agregada DEPOIS da FFT (media de potencias),
    evitando cancelamento artificial de audio estereo em contrafase.

    A soma de potencias espectrais e normalizada pela energia da janela
    (Parseval). Filtros triangulares distribuem a energia entre bandas.
    A escala luminosa e RELATIVA ao pico recente, nao um medidor calibrado dB SPL.
    """

    def __init__(self, fs, canais=2, fps=30, nfft=8192, fmin=40., fmax=12000.,
                 perfil='preciso', sensibilidade=1.0):
        if fs < 8000 or not 1 <= canais <= 32 or not 10 <= fps <= 60:
            raise ValueError('Taxa de amostragem, número de canais ou FPS inválido')
        if nfft not in (2048, 4096, 8192, 16384):
            raise ValueError('FFT deve ser 2048, 4096, 8192 ou 16384')
        if not 20 <= fmin < fmax < fs/2:
            raise ValueError('Frequências fora da faixa de Nyquist')
        if perfil not in PERFIS or not 0.25 <= sensibilidade <= 4:
            raise ValueError('Perfil ou sensibilidade inválidos')
        self.fs, self.canais, self.fps, self.nfft = fs, canais, fps, nfft
        self.hop = max(1, round(fs / fps))
        self.dt = self.hop / fs
        self.perfil = PERFIS[perfil]
        self.sensibilidade = sensibilidade
        self.janela = np.hanning(nfft).astype(np.float32)
        self.norm_potencia = float(nfft * np.sum(self.janela**2))
        self.buffer = np.zeros((nfft, canais), dtype=np.float32)
        self.centros = np.geomspace(fmin, fmax, COLUNAS_FISICAS)
        self.frequencias = np.fft.rfftfreq(nfft, 1/fs)
        log_freq = np.log(np.maximum(self.frequencias, 1e-9))
        delta = np.log(self.centros[1] / self.centros[0])
        log_centros = np.log(self.centros)
        filtros = np.maximum(1 - np.abs(log_centros[:, None] - log_freq[None, :]) / delta, 0)
        filtros[:, (self.frequencias < fmin) | (self.frequencias > fmax)] = 0
        if np.any(filtros.sum(axis=1) < 1e-6):
            raise ValueError('Resolução da FFT insuficiente para as bandas especificadas')
        self.filtros = filtros.astype(np.float32)
        self.estado = np.zeros(COLUNAS_FISICAS, np.float32)
        self.ref_rms = 1e-6
        self.ataque = 1 - math.exp(-self.dt / self.perfil.ataque)
        self.queda = 1 - math.exp(-self.dt / self.perfil.queda)
        self.decaimento = math.exp(-self.dt / self.perfil.decaimento_referencia)
        self.rms = 0.
        self.energias = np.zeros(COLUNAS_FISICAS, np.float32)

    def potencia_espectral(self):
        """Potencia unilateral por bin, sem gate e normalizada pela energia de Hann."""
        fft = np.fft.rfft(self.buffer * self.janela[:, None], axis=0)
        potencia = np.mean(np.abs(fft)**2, axis=1)
        # Potencia RMS de um lado do espectro; DC/Nyquist nao duplicados.
        potencia *= 2.0 / self.norm_potencia
        potencia[0] *= .5
        if self.nfft % 2 == 0:
            potencia[-1] *= .5
        return potencia

    def atualizar_alturas(self, alvo):
        """Avanca a resposta de primeira ordem por um quadro e arredonda a saida."""
        coef = np.where(alvo > self.estado, self.ataque, self.queda)
        self.estado += coef * (alvo - self.estado)
        return np.clip(np.rint(self.estado), 0, ALTURA_MAX).astype(np.uint8)

    def analisar(self, bloco):
        x = np.asarray(bloco, dtype=np.float32)
        if x.ndim == 1 and self.canais == 1:
            x = x.reshape(-1, 1)
        if x.ndim != 2 or x.shape[1] != self.canais or not np.isfinite(x).all():
            raise ValueError('O áudio deve ser uma matriz [amostras, canais] com valores finitos')
        n = len(x)
        if n >= self.nfft:
            self.buffer[:] = x[-self.nfft:]
        elif n > 0:
            self.buffer[:-n] = self.buffer[n:]
            self.buffer[-n:] = x

        # Pico de nivel recente usando janela curta (~20-40 ms).
        trecho = self.buffer[-min(self.hop, self.nfft):]
        self.rms = float(np.sqrt(np.mean(trecho.astype(np.float64)**2)))
        if self.rms < 0.00075:  # ~-62.5 dBFS RMS; evita luz no silencio.
            alvo = np.zeros(COLUNAS_FISICAS, np.float32)
            self.ref_rms *= self.decaimento
            self.energias.fill(0)
        else:
            potencia = self.potencia_espectral()
            bandas_rms = np.sqrt(np.maximum(self.filtros @ potencia, 0))
            self.energias = bandas_rms.astype(np.float32)
            pico = float(np.max(bandas_rms))
            self.ref_rms = max(pico, self.ref_rms * self.decaimento, 1e-6)
            # dB relativos ao maior pico recente; unicas alteracoes sao
            # ganho global e suavizacao temporal, nao reforco arbitrario de banda.
            niveis_db = 20 * np.log10(np.maximum(bandas_rms, 1e-10) / self.ref_rms)
            niveis_db += 20 * math.log10(self.sensibilidade)
            intensidade = np.clip(1.0 + niveis_db / self.perfil.dinamica_db, 0, 1)
            # Descarta vazamento espectral muito abaixo do maior pico.
            intensidade[niveis_db < -self.perfil.dinamica_db] = 0
            alvo = ALTURA_MAX * intensidade.astype(np.float32)

        return self.atualizar_alturas(alvo)


def listar_audio():
    import pyaudiowpatch as pyaudio
    with pyaudio.PyAudio() as pa:
        print('Dispositivos WASAPI de retorno de áudio:')
        for d in pa.get_loopback_device_info_generator():
            print(f'  {d["index"]:>3}: {d["name"]} ({int(d["defaultSampleRate"])} Hz; '
                  f'{int(d["maxInputChannels"])} canais)')


def barras(alturas):
    simbolos = ' ▁▂▃▄▅▆'
    return ''.join(simbolos[int(h)] for h in alturas)


def demonstracao():
    fs, fps, nfft = 48000, 30, 8192
    analisador = AnaliseEspectral(fs, 2, fps, nfft)
    print('[DEMONSTRAÇÃO] Tons puros de 80 Hz, 440 Hz e 3000 Hz, sem teclado.')
    n = analisador.hop
    pos = np.arange(n, dtype=np.float64)
    for freq in (80., 440., 3000.):
        analisador = AnaliseEspectral(fs, 2, fps, nfft)
        for k in range(18):
            t = (pos + k*n) / fs
            x = (0.20 * np.sin(2*np.pi*freq*t)).astype(np.float32)
            h = analisador.analisar(np.column_stack((x, x)))
        c = int(np.argmax(analisador.energias))
        print(f'[DEMONSTRAÇÃO] {freq:>5.0f} Hz -> coluna {c:02d}, '
              f'centro {analisador.centros[c]:.0f} Hz | {barras(h)}')


def autoteste():
    assert checksum([13, 0, 0, 0, 0, 0, 0]) == 242
    p = comando_alturas([6] * COLUNAS_FISICAS)
    assert p[:8] == [13, 0, 0, 0, 0, 0, 0, 242]
    assert p[8:27] == [6] * 19 and p[27:29] == [0, 0]
    assert len(feature(p)) == 65
    assert comando_modo('arco-iris', (250, 0, 0))[4] == 0
    assert comando_modo('fixa', (20, 120, 255))[4:8] == [4, 20, 120, 250]
    assert parse_rgb('#00A0FF') == (0, 160, 255)

    class Simulado:
        def __init__(self):
            self.dados = []
        def send_feature_report(self, report):
            self.dados.append(bytes(report))
            return len(report)
    dev = Simulado()
    escrever(dev, comando_modo('arco-iris', (250, 0, 0)))
    escrever(dev, p)
    assert [r[1] for r in dev.dados] == [7, 13]
    assert all(len(r) == 65 for r in dev.dados)

    fs = 48000
    ana = AnaliseEspectral(fs, 2, 30, 8192)
    assert ana.filtros.shape == (19, 4097)
    hop = ana.hop
    for f in (80, 440, 3000):
        ana = AnaliseEspectral(fs, 2, 30, 8192)
        for k in range(16):
            t = (np.arange(hop) + hop*k) / fs
            x = .20 * np.sin(2*np.pi*f*t)
            # Dois canais em contrafase: somar L+R apagaria o sinal.
            saida = ana.analisar(np.column_stack([x, -x]).astype(np.float32))
        coluna = int(np.argmax(ana.energias))
        ideal = int(np.argmin(np.abs(np.log(ana.centros / f))))
        assert abs(coluna - ideal) <= 1, (f, coluna, ideal)
        assert saida.max() >= 3, (f, saida)
    for _ in range(30):
        saida = ana.analisar(np.zeros((hop, 2), np.float32))
    assert saida.max() == 0, 'Silencio deveria apagar todos os LEDs'
    print('AUTOTESTE OK: USB 65B, 19+2 colunas, FFT/energia, tons e estéreo em contrafase.')
    print('Autoteste executado sem acesso ao USB nem ao áudio do Windows.')


def executar_audio(args, dev, estado):
    import pyaudiowpatch as pyaudio
    with pyaudio.PyAudio() as pa:
        if args.dispositivo is None:
            info = pa.get_default_wasapi_loopback()
        else:
            info = pa.get_device_info_by_index(args.dispositivo)
            if not info.get('isLoopbackDevice', False):
                raise ValueError('O índice informado não corresponde a um dispositivo WASAPI de retorno de áudio')
        fs = int(info['defaultSampleRate'])
        nch = int(info['maxInputChannels'])
        if fs / 2 <= args.fmax:
            raise ValueError(f'fmax={args.fmax} Hz excede Nyquist ({fs/2:.0f} Hz)')
        ana = AnaliseEspectral(fs, nch, args.fps, args.fft,
                              args.fmin, args.fmax, args.perfil, args.sensibilidade)
        print(f'[ÁUDIO] {info["name"]}: {fs} Hz / {nch} canais')
        print(f'[FFT] N={args.fft}, resolução={fs/args.fft:.2f} Hz, '
              f'janela={args.fft/fs*1000:.1f} ms; {args.fps} FPS')
        print('[MAPA] 19 bandas nos índices 0..18; demais bytes de alturas zerados.')
        print('[FREQUÊNCIAS] ' + ' | '.join(f'{i}:{c:.0f}' for i, c in enumerate(ana.centros)))
        print('[INFO] Ctrl+C para parar.')
        with pa.open(format=pyaudio.paInt16, channels=nch, rate=fs,
                     input=True, input_device_index=info['index'],
                     frames_per_buffer=ana.hop, start=False) as stream:
            if dev is not None:
                estado['modo'] = True
                escrever(dev, comando_modo(args.cor, args.rgb))
                print('[HID] Modo 22 ativado; esperando 5 segundos...')
                time.sleep(5)
                escrever(dev, comando_alturas(np.zeros(COLUNAS_FISICAS, np.uint8)))
            stream.start_stream()
            relogio = time.monotonic()
            quadros, estouros = 0, 0
            while True:
                try:
                    dados = stream.read(ana.hop, exception_on_overflow=False)
                except OSError:
                    estouros += 1
                    continue
                raw = np.frombuffer(dados, dtype=np.int16)
                if raw.size != ana.hop * nch:
                    estouros += 1
                    continue
                amostras = raw.reshape(-1, nch).astype(np.float32) / 32768.
                alturas = ana.analisar(amostras)
                if dev is not None:
                    escrever(dev, comando_alturas(alturas))
                quadros += 1
                agora = time.monotonic()
                if agora - relogio >= 1:
                    print(f'RMS={ana.rms:.4f} | {barras(alturas)} | '
                          f'{quadros/(agora-relogio):.1f} FPS | falhas={estouros}', flush=True)
                    relogio, quadros, estouros = agora, 0, 0


def principal():
    p = argparse.ArgumentParser(description='Espectrômetro X98 Pro V3 (19 bandas físicas)')
    p.add_argument('--teste', action='store_true', help='executar o autoteste sem teclado')
    p.add_argument('--demonstracao', action='store_true', help='analisar três tons sintéticos sem teclado')
    p.add_argument('--demo', dest='demonstracao', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--listar-audio', action='store_true', help='listar dispositivos WASAPI de retorno de áudio')
    p.add_argument('--sem-teclado', action='store_true', help='analisar áudio ao vivo sem usar HID')
    p.add_argument('--dispositivo', type=int, default=None)
    p.add_argument('--perfil', choices=tuple(PERFIS), default='preciso')
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--fft', type=int, choices=(2048, 4096, 8192, 16384), default=8192)
    p.add_argument('--fmin', type=float, default=40.)
    p.add_argument('--fmax', type=float, default=12000.)
    p.add_argument('--sensibilidade', type=float, default=1.)
    p.add_argument('--cor', choices=('arco-iris', 'fixa', 'rainbow'),
                   default='arco-iris', metavar='{arco-iris,fixa}')
    p.add_argument('--rgb', type=parse_rgb, default=(250, 0, 0))
    a = p.parse_args()
    if a.teste:
        autoteste()
        return
    if a.demonstracao:
        demonstracao()
        return
    if a.listar_audio:
        listar_audio()
        return
    if not (0.25 <= a.sensibilidade <= 4):
        p.error('Sensibilidade: 0.25 a 4')
    if not (20 <= a.fmin < a.fmax):
        p.error('Faixa de frequências inválida')
    dev, backup, estado = None, None, {'modo': False}
    try:
        if not a.sem_teclado:
            dev, backup = conectar_verificado()
        executar_audio(a, dev, estado)
    except KeyboardInterrupt:
        print('\n[INFO] Interrompido pelo usuário.')
    finally:
        if dev is not None:
            if estado['modo'] and backup is not None:
                try:
                    escrever(dev, comando_alturas(np.zeros(COLUNAS_FISICAS, np.uint8)))
                    config = [0x07] + list(backup)
                    escrever(dev, config + [checksum(config)])
                    print('[HID] Comando de restauração enviado. Confira os LEDs.')
                except Exception as exc:
                    print(f'[AVISO] Falha ao restaurar a configuração ({exc})')
                    print('[AVISO] Reaplique o perfil no aplicativo do fabricante.')
            dev.close()
            print('[HID] Conexão fechada.')


if __name__ == '__main__':
    try:
        principal()
    except Exception as exc:
        print(f'[ERRO] {exc}', file=sys.stderr)
        sys.exit(1)
