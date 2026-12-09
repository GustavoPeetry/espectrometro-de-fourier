# Modelo matemático e implementação

O perfil de referência da [Parte 2](artigos/parte-2.pdf) usa a V3. O módulo [`espectrometro_x98_v3`](../codigo/espectrometro_x98_v3.py) aplica a análise a cada novo bloco de áudio. Aqui, $n$ indexa amostras, $k$ indexa bins e $j=1,\dots,19$ numera as colunas físicas da esquerda para a direita. O programa usa índices de coluna de 0 a 18.

## DFT e janela

Para o canal $c$, a janela móvel guarda os $N$ últimos valores. A janela de Hann simétrica atenua as extremidades do recorte e reduz os lóbulos laterais, com um lóbulo principal mais largo. A FFT calcula a DFT do trecho janelado $y_c[n]=x_c[n]w[n]$.

$$
w[n]=\tfrac12\left(1-\cos\tfrac{2\pi n}{N-1}\right),\qquad
X_c[k]=\sum_{n=0}^{N-1} y_c[n]e^{-i 2\pi kn/N},\qquad
f_k=k\,f_s/N .
$$

A entrada real tem simetria conjugada. A função `numpy.fft.rfft` retorna $N/2+1$ bins para $N$ par, entre DC e Nyquist. Com $N=8192$ e $f_s=48\,000$ Hz, o espaçamento é 5,859375 Hz e a janela cobre 170,67 ms. Um salto de 1600 amostras representa 33,33 ms. [Manual NumPy sobre DFT](https://numpy.org/doc/2.1/reference/routines.fft.html) · [Janela de Hann](https://numpy.org/doc/2.1/reference/generated/numpy.hanning.html)

## Parseval e potência unilateral

Para um canal e uma DFT sem escala na direção direta, a energia discreta do trecho janelado é

$$
\sum_n\lvert y_c[n]\rvert^2
=\frac{1}{N}\sum_{k=0}^{N-1}\lvert X_c[k]\rvert^2
=\frac{1}{N}\sum_{k=0}^{N/2} a_k\lvert X_c[k]\rvert^2,
\qquad
a_k = \begin{cases}1 & k=0\ \text{ou}\ k=N/2 \\ 2 & 0<k<N/2.\end{cases}
$$

Na V3, $U_w=\sum_n w[n]^2$ e $C$ é o número de canais. Cada bin contribui com

$$
P[k]=\frac{a_k}{N U_w}\frac{1}{C}\sum_{c=1}^C\lvert X_c[k]\rvert^2,
\qquad
\sum_k P[k]=\frac{1}{C U_w}\sum_c\sum_n\lvert x_c[n]w[n]\rvert^2 .
$$

A soma é a média quadrática dos canais ponderada por $w^2$. Dividir por $U_w$ compensa a energia da janela. Para recompor a energia janelada média por canal, multiplica-se a soma por $U_w$. A média ocorre após elevar os módulos ao quadrado, portanto canais iguais em oposição de fase ainda contribuem. A normalização tem unidade de amplitude digital ao quadrado por bin.

## Bandas, altura-alvo e EDO

As extremidades da faixa são centros da primeira e da última coluna. Os triângulos são definidos em log-frequência e zerados fora de 40–12.000 Hz. Seus pesos somam um para cada bin dentro da faixa.

$$
f_j=40\,(12000/40)^{(j-1)/18},\qquad
\delta=\frac{\ln(12000/40)}{18},\qquad
b_j(k)=\max\!\left(0,1-\frac{|\ln(f_k/f_j)|}{\delta}\right),\quad
40\leq f_k\leq12000 .
$$

$$
P_j=\sum_k b_j(k)P[k],\qquad R_j=\sqrt{P_j}.
$$

A V3 compara o RMS de cada coluna ao pico recente $R_{\rm ref}$. A referência é o maior entre o pico atual, a referência anterior com decaimento exponencial (3 s no perfil preciso) e um piso numérico. Com sensibilidade unitária e entrada acima do limiar de silêncio,

$$
L_j=20\log_{10}\!\left(\frac{\max(R_j,10^{-10})}{R_{\rm ref}}\right),\qquad
u_j = 6\,\operatorname{clip}_{[0,\,1]}\left(1 + \frac{L_j}{38}\right).
$$

Uma banda 38 dB abaixo da referência recebe alvo zero. O pico atual recebe alvo seis quando coincide com a referência. A sensibilidade acrescenta $20\log_{10}(s)$ a $L_j$. Um RMS do bloco recente abaixo de 0,00075 coloca todos os alvos em zero.

A altura interna $h$ segue $\tau\, dh/dt=u-h$. Para alvo constante no quadro, a solução exata aplicada a cada atualização é

$$
h_{m+1}=h_m+(1-e^{-\Delta t/\tau})(u_m-h_m).
$$

O programa usa $\tau=45$ ms se $u_m>h_m$ e $\tau=160$ ms nos demais casos. O estado continua fracionário. A saída é arredondada e limitada a 0–6. Cores fixas ou multicoloridas pertencem ao efeito do teclado.

## Teoria, artigo e implementação

| Item | Referência da Parte 2 | V3 consolidada e reprodução |
| --- | --- | --- |
| Taxa e janela | 48.000 Hz, $N=8192$, Hann | Valores do exemplo. Ao vivo, a taxa vem do dispositivo WASAPI e a FFT pode ser selecionada. |
| Salto, resolução e atualização | 1600 amostras, 5,86 Hz, 170,67 ms, 30 FPS | `hop = round(fs / fps)`. Os 30 FPS são a cadência nominal de quadros do exemplo. A duração da janela é o horizonte de análise. |
| Parseval | Equação (2), energia janelada com DFT bilateral | Implementação unilateral com DC e Nyquist sem duplicação, média de potências por canal e divisão pela energia da janela. Erro relativo de cerca de $1{,}4\times10^{-7}$ para o tom. |
| Bandas | 19 centros de 40 Hz a 12 kHz, interpolação triangular | Centros geométricos inclusive nos extremos. Pesos calculados em log-frequência. |
| Tom de 440 Hz | Bin 75, 439,45 Hz | Bin 75, 439,453125 Hz, grade fracionária 75,09333. |
| Colunas 8 e 9 | Centros 367,61 e 504,66 Hz, RMS ≈ 0,093 e 0,107 | RMS 0,09304 e 0,10651. Índices internos 7 e 8. O terminal mostra `08` para o pico na nona coluna. |
| Faixa de alturas | 0 a 6, faixa dinâmica de 38 dB | Referência adaptativa, sensibilidade e corte de silêncio explicam por que a mesma intensidade pode render alturas diferentes conforme o contexto. |
| Ataque e decaimento | 45 ms e 160 ms, primeiro quadro ≈ 3,14 | Estado 3,13944 após 33,33 ms, saída inteira 3. O estado seguinte parte do valor fracionário. |

Para o tom ideal com amplitude 0,20, a potência média é $0{,}20^2/2=0{,}02$. Avaliando os filtros em 440 Hz, a aproximação de uma linha espectral fornece RMS 0,09303 e 0,10652. A FFT distribui parte da potência por bins vizinhos devido à janela e ao desalinhamento do tom com a grade. Integrar esses bins produz os níveis simulados. Na senoide isolada, a nona banda fica cerca de 1,17 dB acima da oitava. A diferença é pequena diante dos 38 dB de faixa dinâmica. Com o degrau sustentado, a quantização permite que ambas apareçam na altura seis.

Consulte os [dados e gráficos reproduzíveis](../resultados/README.md) e a [revisão de versões e da evidência sobre o teclado](auditoria.md).
