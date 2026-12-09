# Visualizadores de áudio em espetáculos e apresentações de DJs

*Aplicação da Transformada de Fourier e de equações diferenciais em um teclado RGB*

Gustavo Petry · Engenharia de Computação · UTFPR, Campus Toledo

Esboço para a Entrega 3 de Cálculo 4 · 10 de dezembro de 2026

## 1. Introdução

Em espetáculos e apresentações de DJs, graves, médios e agudos podem controlar efeitos visuais que mudam com a música. A Parte 1 propôs estudar essa ligação a partir da decomposição de Fourier. A Parte 2 traduziu a proposta em um método computacional. O protótipo em Python aplica o método à iluminação de um teclado Attack Shark X98 Pro, com uma barra para cada faixa espectral. O objetivo deste mini-relatório é mostrar como as frequências do áudio determinam as barras e como a suavização controla sua evolução.

## 2. Modelo matemático

Em um trecho de $N$ amostras de um canal, a janela de Hann $w[n]$ atenua as extremidades. A DFT de $y[n]=x[n]w[n]$ dá

$$
X[k]=\sum_{n=0}^{N-1} y[n]e^{-i2\pi kn/N},\qquad f_k=\frac{k f_s}{N}.
$$

Pela Identidade de Parseval, $\sum_n|y[n]|^2=N^{-1}\sum_k|X[k]|^2$. No espectro unilateral, os bins interiores são duplicados em potência para incorporar seus pares negativos. DC e Nyquist entram uma vez. Com a normalização pela energia da janela e a média entre canais, obtém-se a potência $P[k]$. O nível eficaz de uma banda é $R_j=\sqrt{\sum_k b_j(k)P[k]}$, em que os pesos triangulares $b_j(k)$ distribuem a potência entre centros vizinhos em escala logarítmica.

O programa usa os níveis relativos em decibéis para calcular um alvo $u$ entre 0 e 6. A altura $h$ evolui segundo $\tau\,dh/dt=u-h$. Para alvo fixo num quadro de duração $\Delta t$, vale

$$
h_{\rm novo}=h_{\rm anterior}+(1-e^{-\Delta t/\tau})(u-h_{\rm anterior}).
$$

## 3. Método utilizado

Uma janela de 8192 amostras a 48 kHz cobre 170,67 ms. O programa desloca a janela em 1600 amostras e calcula uma FFT real por canal a cada 33,33 ms. A média das potências evita que a oposição de fase entre canais apague um tom. As 19 bandas têm centros entre 40 Hz e 12 kHz. Com 38 dB de faixa dinâmica, a altura de cada banda aproxima-se do alvo com constante de ataque de 45 ms e de decaimento de 160 ms. Após a suavização, o programa arredonda a altura para a saída RGB. A validação usa sinais sintéticos e a implementação da Parte 2.

## 4. Exemplo e simulação

Para $x(t)=0{,}20\sin(2\pi\cdot440t)$, a posição na grade da DFT é $440N/f_s\approx75{,}09$. O máximo observado na FFT ocorre no bin 75, cuja frequência é 439,45 Hz. Os centros vizinhos são 367,61 e 504,66 Hz, correspondentes à oitava e à nona colunas. A simulação obtém RMS de 0,09304 e 0,10651. Esses valores correspondem a cerca de 43% e 57% da potência do tom. A verificação de Parseval no trecho janelado apresentou erro relativo de cerca de $1{,}4\times10^{-7}$.

![Senoide, potência espectral e distribuição pelas colunas](../../resultados/fourier-440hz.png)

**Figura 1.** Simulação da senoide de 440 Hz. De cima para baixo, o início do trecho no tempo, a potência em torno do bin de pico e a potência distribuída às 19 colunas. Os marcadores representam a aproximação teórica de uma linha espectral em 440 Hz.

Em um segundo ensaio, o alvo passou de zero para seis. Em 33,33 ms, a equação fornece $6(1-e^{-33{,}33/45})\approx3{,}14$, arredondado para três pelo programa. Após impor alvo zero aos 400 ms, a altura caiu mais lentamente, com constante de 160 ms. [Figura 2 — Resposta temporal simulada](../../resultados/resposta-temporal.png)

## 5. Interpretação dos resultados

Uma única nota pode iluminar duas colunas porque o tom cai entre os centros das bandas e recebe pesos em ambas. No teste, a nona coluna recebeu mais potência, mas a diferença de altura pode sumir após o arredondamento. A EDO produz uma subida rápida e uma queda mais gradual. A curva do teste descreve o estado calculado pelo programa. Os registros históricos do teclado documentam o funcionamento do transporte e as 19 colunas visíveis em outro ensaio, sem medir a resposta óptica do degrau. [Evidência histórica](../auditoria.md#comunicação-com-o-teclado)

## Referências

- PETRY, Gustavo. *Visualizadores de áudio em espetáculos e DJ sets — uma aplicação da Transformada de Fourier e equações diferenciais na arte generativa*. Cálculo 4, UTFPR, Campus Toledo, 2026. [Parte 1](../artigos/parte-1.pdf) · [Parte 2](../artigos/parte-2.pdf)
- NUMPY DEVELOPERS. *Discrete Fourier Transform (numpy.fft)*. NumPy v2.1 Manual, 2024. [Manual](https://numpy.org/doc/2.1/reference/routines.fft.html)
- NUMPY DEVELOPERS. *numpy.hanning*. NumPy v2.1 Manual, 2024. [Definição da janela](https://numpy.org/doc/2.1/reference/generated/numpy.hanning.html)
