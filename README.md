# Espectrômetro de Fourier

Visualizador de espectro de áudio em tempo real que controla 19 colunas de iluminação do teclado Attack Shark X98 Pro. O projeto surgiu em Cálculo 4 para estudar a matemática dos efeitos visuais que reagem à música em espetáculos e apresentações de DJs.

![Simulação de uma senoide de 440 Hz, dos bins da FFT e da potência distribuída pelas 19 colunas do teclado](resultados/fourier-440hz.png)

## Demonstração prática

[![Colunas RGB do Attack Shark X98 Pro durante a execução do AudioPlus](recursos/demonstracao-espectrometro-fourier.jpg)](https://github.com/GustavoPeetry/espectrometro-de-fourier/releases/download/demonstracao-pratica/demonstracao-espectrometro-fourier.mp4)

[Assistir à demonstração completa (MP4, 46 s, sem áudio)](https://github.com/GustavoPeetry/espectrometro-de-fourier/releases/download/demonstracao-pratica/demonstracao-espectrometro-fourier.mp4)

O registro de Gustavo Petry mostra o teclado físico enquanto as barras do terminal e a iluminação das teclas variam durante a reprodução de música. O comando visível na gravação identifica o **AudioPlus**, versão anterior à V3. O vídeo mostra a resposta qualitativa do teclado. Os gráficos e os testes da V3 usam sinais sintéticos.

## Como funciona

O WASAPI do Windows captura o áudio reproduzido pelo sistema por meio do retorno de áudio (loopback). O analisador aplica uma janela de Hann e calcula a FFT real de cada canal. Em seguida, calcula a média das potências para preservar sinais estéreo em contrafase. A normalização baseada na Identidade de Parseval fornece a potência unilateral por bin. Filtros triangulares sobrepostos distribuem essa potência por 19 bandas com centros espaçados em escala logarítmica, de 40 Hz a 12 kHz. O valor eficaz (RMS) de cada banda é convertido em um nível relativo em decibéis e, em seguida, em uma altura-alvo de 0 a 6. Uma equação diferencial de primeira ordem suaviza as alturas antes da quantização e do envio opcional via USB HID.

A configuração de referência usa 48 kHz, uma janela de 8.192 amostras (170,67 ms), um deslocamento de 1.600 amostras (30 atualizações por segundo) e um espaçamento de 5,86 Hz entre bins. O perfil padrão tem faixa dinâmica de 38 dB, ataque de 45 ms e decaimento de 160 ms.

## Executar a simulação

Use Python 3.14 e rode os comandos na raiz do repositório. A instalação e a execução foram verificadas no Windows x64. As simulações com sinais sintéticos usam apenas NumPy e Matplotlib e dispensam a entrada de áudio e o teclado.

~~~sh
python -m venv .venv
# Ative o ambiente no PowerShell:
.venv\Scripts\Activate.ps1
# No macOS ou Linux: source .venv/bin/activate
python -m pip install -r dependencias.txt
python -m codigo.espectrometro_x98_v3 --demonstracao
python -m unittest discover -s testes -v
python -m exemplos.reproduzir_artigo --saida resultados
~~~

A demonstração no terminal analisa tons de 80, 440 e 3.000 Hz. O programa de reprodução gera os gráficos e os arquivos CSV e JSON na pasta [resultados](resultados/README.md).

| Checagem | Resultado com sinal sintético |
| --- | --- |
| Tom de 440 Hz com amplitude 0,20 | Pico no bin 75 (439,453 Hz) |
| Colunas físicas 8 e 9 | RMS de 0,09304 e 0,10651, respectivamente |
| Primeiro quadro após o alvo passar de 0 para 6 | Estado de 3,1394 após 33,33 ms, com altura inteira de 3 |
| Parseval no sinal com janela de Hann | Erro relativo de aproximadamente 1,4 × 10⁻⁷ |

## Áudio ao vivo e teclado

Execute estes comandos no Windows. O analisador usa a taxa de amostragem e o número de canais do dispositivo de áudio selecionado. Para reproduzir a configuração de referência, ajuste esse dispositivo para 48 kHz.

~~~sh
python -m codigo.espectrometro_x98_v3 --listar-audio
python -m codigo.espectrometro_x98_v3 --sem-teclado
~~~

A demonstração física usa o **Attack Shark X98 Pro** conectado por um cabo USB de dados, na interface identificada pelo VID:PID `3151:5002` e pelo ID de dispositivo `2934`. Feche o aplicativo do fabricante antes de iniciar. O comando abaixo seleciona o modo musical 22 e envia as alturas das barras. A mudança de modo pode ficar salva como preferência de iluminação. Ao encerrar normalmente, o programa tenta restaurar a configuração anterior.

~~~sh
python -m codigo.espectrometro_x98_v3 --perfil preciso --fft 8192 --cor arco-iris
~~~

A compatibilidade com outros modelos, revisões e modos sem fio segue sem verificação. O modo musical do teclado exibe as barras com seu próprio efeito de cores. As alturas representam níveis relativos de áudio, e os 30 FPS correspondem ao deslocamento da janela na configuração de referência. A captura USB histórica vem de um ensaio anterior com o aplicativo do fabricante. O analisador e o formato dos relatórios HID foram verificados sem o teclado nesta consolidação.

## Materiais do projeto

- [Partes 1 e 2 do artigo](documentacao/artigos/README.md)
- [Modelo matemático e comparação com a implementação](documentacao/modelo-e-implementacao.md)
- [Notas sobre o teclado, auditoria dos arquivos e licenças das dependências](documentacao/auditoria.md)
- [Resultados e legendas dos gráficos](resultados/README.md)
- [Esboço e materiais de apoio da Entrega 3](documentacao/entrega-3/README.md)
- [Demonstração anterior de Fourier com dois tons](recursos/demonstracao-fourier-anterior.png)

**Gustavo Petry** · Engenharia de Computação · UTFPR, Campus Toledo
