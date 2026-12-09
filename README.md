# Fourier RGB Spectrum

A real-time audio spectrum visualizer that drives 19 columns of an Attack Shark X98 Pro keyboard. It grew out of a Calculus IV project on the mathematics behind music-reactive visuals in DJ sets and live shows.

![Simulation of a 440 Hz sine wave, its FFT bins and the power across 19 keyboard columns](results/fourier-440hz.png)

## How it works

Windows WASAPI loopback captures system audio. The analyzer applies a Hann window and a real FFT to each channel, then averages the channel powers so that out-of-phase stereo signals still register. A Parseval-based normalization gives one-sided power per bin. Overlapping triangular filters distribute that power across 19 logarithmically spaced bands from 40 Hz to 12 kHz. Band RMS becomes a relative dB level, then a target height from 0 to 6. A first-order differential equation smooths the bars before quantization and optional USB HID output.

The reference setup uses 48 kHz, an 8,192-sample window (170.67 ms), a 1,600-sample hop (30 updates per second), and a 5.86 Hz bin spacing. The default profile uses a 38 dB display range with 45 ms attack and 160 ms decay.

## Run the simulation

Use Python 3.14 and run from the repository root. Installation and execution were verified on Windows x64. The synthetic paths only use NumPy and Matplotlib and require neither an audio input nor a keyboard.

~~~sh
python -m venv .venv
# Activate the environment in PowerShell:
.venv\Scripts\Activate.ps1
# On macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.espectrometro_x98_v3 --demo
python -m unittest discover -s tests -v
python -m examples.reproduzir_artigo --saida results
~~~

The terminal demo analyzes 80, 440 and 3,000 Hz. The reproduction generates the figures, CSVs and JSON in [results](results/README.md).

| Check | Offline result |
| --- | --- |
| 440 Hz, amplitude 0.20 | Peak at bin 75 (439.453 Hz) |
| Physical columns 8 and 9 | RMS 0.09304 and 0.10651, respectively |
| First frame after the target goes from 0 to 6 | State 3.1394 at 33.33 ms, integer height 3 |
| Parseval on the Hann-windowed test signal | Relative error about 1.4 × 10⁻⁷ |

## Live audio and keyboard

Run these commands on Windows. The analyzer uses the selected endpoint's sample rate and channel count. For the reference setup, set that endpoint to 48 kHz.

~~~sh
python -m src.espectrometro_x98_v3 --listar-audio
python -m src.espectrometro_x98_v3 --sem-teclado
~~~

The physical demo targets the **Attack Shark X98 Pro** over a USB data cable, on the interface identified by VID:PID `3151:5002` and device ID `2934`. Close the vendor app before opening the device. The keyboard command below selects music mode 22 and sends heights. The mode change can persist as a lighting preference. On normal exit, the program attempts to restore the previous lighting configuration.

~~~sh
python -m src.espectrometro_x98_v3 --perfil preciso --fft 8192 --cor rainbow
~~~

Other keyboard models, revisions and wireless modes are unverified. The keyboard mode renders height bars with its built-in color effect. The values are relative audio levels, and the 30 FPS figure describes the reference audio hop. The historical USB capture concerns the earlier vendor-app experiment. This consolidation verified the analyzer and HID framing offline.

## Project materials

- [Parts 1 and 2 of the article](docs/articles/README.md)
- [Mathematical model and implementation comparison](docs/modelo-e-implementacao.md)
- [Hardware notes, source audit and dependency terms](docs/auditoria.md)
- [Results and figure captions](results/README.md)
- [Delivery 3 draft and supporting materials](docs/entrega-3/README.md)
- [Earlier two-tone Fourier demo](assets/legacy-fourier-demo.png)

**Gustavo Petry** · Computer Engineering · UTFPR, Toledo Campus
