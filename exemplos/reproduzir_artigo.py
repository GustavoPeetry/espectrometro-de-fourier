"""Reproduz os resultados da Parte 2 com sinais sintéticos, sem áudio ao vivo ou HID."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from codigo.espectrometro_x98_v3 import ALTURA_MAX, AnaliseEspectral


def experimento_440():
    ana = AnaliseEspectral(48000, canais=1)
    tempo = np.arange(ana.nfft) / ana.fs
    sinal = 0.20 * np.sin(2 * np.pi * 440 * tempo)
    alturas = ana.analisar(sinal)
    potencia = ana.potencia_espectral()
    k = int(np.argmax(potencia))

    # Aproximação analítica de um tom ideal concentrado em 440 Hz.
    log_distancia = np.abs(np.log(440 / ana.centros))
    passo = np.log(ana.centros[1] / ana.centros[0])
    pesos = np.maximum(1 - log_distancia / passo, 0)
    rms_teorico = np.sqrt(pesos * 0.20**2 / 2)

    janela = ana.janela.astype(np.float64)
    filtrado = ana.buffer[:, 0].astype(np.float64) * janela
    energia_tempo = float(filtrado @ filtrado)
    energia_fft = float(potencia.sum(dtype=np.float64) * (janela @ janela))
    return ana, tempo, sinal, potencia, rms_teorico, alturas, k, energia_tempo, energia_fft


def experimento_degrau():
    ana = AnaliseEspectral(48000, canais=1)
    quadros_subida, quadros_queda = 12, 21
    alvos = np.repeat([ALTURA_MAX, 0], [quadros_subida, quadros_queda])
    estado = [0.]
    alturas = [0]
    for alvo in alvos:
        altura = ana.atualizar_alturas(np.full_like(ana.estado, alvo))
        estado.append(float(ana.estado[0]))
        alturas.append(int(altura[0]))

    tempo = np.arange(len(estado)) * ana.dt
    troca = quadros_subida * ana.dt
    teorico = ALTURA_MAX * (1 - np.exp(-np.minimum(tempo, troca) / ana.perfil.ataque))
    teorico *= np.exp(-np.maximum(tempo - troca, 0) / ana.perfil.queda)
    return ana, tempo, troca, np.array(estado), alturas, teorico


def salvar_figuras(saida, tom, degrau):
    ana, tempo, sinal, potencia, ideal, _, k, _, _ = tom
    colunas = np.arange(1, len(ana.centros) + 1)
    plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False})
    fig, (eixo_t, eixo_f, eixo_b) = plt.subplots(3, 1, figsize=(9, 8), layout='constrained')
    fig.suptitle('Seno de 440 Hz no espectrômetro V3', fontsize=16, fontweight='bold')
    trecho = tempo <= 0.012
    eixo_t.plot(1000 * tempo[trecho], sinal[trecho], color='#166b8a', lw=2)
    eixo_t.set(xlabel='Tempo (ms), início da janela', ylabel='Amplitude')

    selecao = np.abs(ana.frequencias - 440) <= 52
    eixo_f.stem(ana.frequencias[selecao], potencia[selecao], basefmt=' ')
    eixo_f.axvline(440, color='#b85026', linestyle='--', label='Frequência do tom')
    eixo_f.annotate(f'bin {k} · {ana.frequencias[k]:.3f} Hz'.replace('.', ','),
                    xy=(ana.frequencias[k], potencia[k]), xytext=(0.04, 0.9),
                    textcoords='axes fraction', arrowprops={'arrowstyle': '->', 'color': '#555'})
    eixo_f.set(xlabel='Frequência (Hz)', ylabel='Potência por bin')
    eixo_f.legend(loc='upper right', frameon=False)

    eixo_b.bar(colunas, ana.energias**2, color='#166b8a', label='V3 · janela de Hann')
    eixo_b.scatter(colunas[7:9], ideal[7:9]**2, s=65, marker='D', facecolors='none',
                   edgecolors='#b85026', zorder=3, label='Tom ideal · energia em 440 Hz')
    eixo_b.set(xticks=colunas, xlabel='Coluna física (1–19)', ylabel='Potência por banda')
    eixo_b.legend(loc='upper right', frameon=False)
    for eixo in (eixo_t, eixo_f, eixo_b):
        eixo.grid(axis='y', alpha=.2)
        eixo.set_axisbelow(True)
    fig.savefig(saida / 'fourier-440hz.png', dpi=170)
    plt.close(fig)

    ana, tempo, troca, estado, alturas, _ = degrau
    curva_t = np.linspace(0, tempo[-1], 600)
    curva = ALTURA_MAX * (1 - np.exp(-np.minimum(curva_t, troca) / ana.perfil.ataque))
    curva *= np.exp(-np.maximum(curva_t - troca, 0) / ana.perfil.queda)
    fig, ax = plt.subplots(figsize=(9, 4.4), layout='constrained')
    ax.set_title('Resposta de primeira ordem a um degrau de altura', fontsize=15, fontweight='bold')
    ax.step([0, troca * 1000, tempo[-1] * 1000], [6, 0, 0], where='post',
            color='#6a6f77', linestyle=':', label='Alvo')
    ax.step(1000 * tempo, alturas, where='post', color='#b85026', alpha=.8,
            label='Altura inteira (simulação)')
    ax.plot(1000 * curva_t, curva, color='#166b8a', lw=1.8, label='Solução contínua')
    ax.scatter(1000 * tempo, estado, s=24, facecolors='white', edgecolors='#166b8a',
               zorder=3, label='Estado V3 a cada quadro')
    ax.set(xlabel='Tempo (ms)', ylabel='Altura da barra (0–6)', ylim=(-.15, 6.55))
    ax.set_yticks(np.arange(7))
    ax.grid(axis='y', alpha=.2)
    ax.legend(loc='upper right', frameon=False)
    fig.savefig(saida / 'resposta-temporal.png', dpi=170)
    plt.close(fig)


def salvar_dados(saida, tom, degrau):
    ana, _, _, potencia, ideal, alturas, k, energia_tempo, energia_fft = tom
    _, tempo, troca, estado, altura_degrau, teorico = degrau

    resumo = {
        'tipo': 'simulação com entrada sintética',
        'amostragem_hz': ana.fs,
        'nfft': ana.nfft,
        'hop_amostras': ana.hop,
        'resolucao_hz': ana.fs / ana.nfft,
        'janela_ms': 1000 * ana.nfft / ana.fs,
        'fps': ana.fs / ana.hop,
        'colunas': len(ana.centros),
        'faixa_hz': [float(ana.centros[0]), float(ana.centros[-1])],
        'dinamica_db': ana.perfil.dinamica_db,
        'ataque_ms': 1000 * ana.perfil.ataque,
        'decaimento_ms': 1000 * ana.perfil.queda,
        'tom_hz': 440,
        'amplitude_tom': 0.20,
        'posicao_na_grade': 440 * ana.nfft / ana.fs,
        'bin_maximo': k,
        'frequencia_do_bin_hz': float(ana.frequencias[k]),
        'rms_colunas_8_e_9': ana.energias[7:9].tolist(),
        'rms_tom_ideal_colunas_8_e_9': ideal[7:9].tolist(),
        'pesos_bin_maximo_colunas_8_e_9': ana.filtros[7:9, k].tolist(),
        'fracao_potencia_colunas_8_e_9': (ana.energias[7:9]**2 / potencia.sum()).tolist(),
        'potencia_total_unilateral': float(potencia.sum(dtype=np.float64)),
        'parseval_energia_tempo_com_hann': energia_tempo,
        'parseval_energia_fft_com_hann': energia_fft,
        'parseval_erro_relativo': abs(energia_fft - energia_tempo) / energia_tempo,
        'degrau_primeiro_quadro_ms': 1000 * tempo[1],
        'degrau_primeiro_estado_teorico': float(teorico[1]),
        'degrau_primeiro_estado_v3': float(estado[1]),
        'degrau_primeira_altura_inteira': altura_degrau[1],
        'degrau_erro_maximo': float(np.max(np.abs(estado - teorico))),
    }
    (saida / 'reproducao-440hz.json').write_text(
        json.dumps(resumo, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n'
    )
    with (saida / 'bandas-440hz.csv').open('w', newline='', encoding='utf-8') as arq:
        dados = csv.writer(arq, lineterminator='\n')
        dados.writerow(['coluna', 'centro_hz', 'potencia_v3', 'potencia_ideal', 'rms_v3', 'rms_ideal', 'altura_primeiro_quadro'])
        for i, (centro, rms, ref, altura) in enumerate(zip(ana.centros, ana.energias, ideal, alturas), 1):
            dados.writerow([i, f'{centro:.8f}', f'{rms**2:.10g}', f'{ref**2:.10g}',
                            f'{rms:.10g}', f'{ref:.10g}', int(altura)])
    with (saida / 'resposta-temporal.csv').open('w', newline='', encoding='utf-8') as arq:
        dados = csv.writer(arq, lineterminator='\n')
        dados.writerow(['tempo_ms', 'alvo_no_intervalo_seguinte', 'estado_teorico', 'estado_v3', 'altura_v3'])
        for t, ref, sim, h in zip(tempo, teorico, estado, altura_degrau):
            dados.writerow([f'{1000*t:.8f}', 6 if t < troca else 0, f'{ref:.9f}', f'{sim:.9f}', h])
    return resumo


def principal():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saida', type=Path, default=Path('resultados'))
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    tom, degrau = experimento_440(), experimento_degrau()
    resumo = salvar_dados(args.saida, tom, degrau)
    salvar_figuras(args.saida, tom, degrau)
    print(json.dumps(resumo, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    principal()
