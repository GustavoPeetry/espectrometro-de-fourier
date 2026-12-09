# Resultados

A reprodução usa Python com NumPy e Matplotlib, sem entrada de áudio ou teclado. A partir da raiz, use `python -m exemplos.reproduzir_artigo --saida resultados`.

| Artefato | Evidência |
| --- | --- |
| [Tom de 440 Hz](fourier-440hz.png) | Simulação. Início da senoide, potência nos bins em torno do pico e distribuição de potência pelas 19 bandas. Marcadores nas colunas 8 e 9 representam o tom ideal. |
| [Degrau de altura](resposta-temporal.png) | Solução teórica contínua, estado V3 amostrado a 30 quadros/s e altura inteira simulada. A troca de alvo para zero ocorre aos 400 ms. |
| [Valores da reprodução](reproducao-440hz.json) | Configuração, centro do bin, RMS das duas bandas, frações de potência, checagem de Parseval e erro da solução discretizada. |
| [Bandas](bandas-440hz.csv) e [estado por quadro](resposta-temporal.csv) | Dados que alimentam as figuras, com frequência, potência e RMS por coluna e estado contínuo/arredondado por instante. |
| [Tráfego USB histórico](usb-historico.csv) | Medições passivas agregadas de duas capturas locais. As estatísticas descrevem o barramento no ensaio original. [Método e limites](../documentacao/auditoria.md#comunicação-com-o-teclado) |
| [Demonstração anterior](../recursos/demonstracao-fourier-anterior.png) | Gráfico didático já existente dos tons de 220 e 880 Hz, gerado pelo protótipo de 21 bandas. |

O bin de maior potência foi o 75 (439,453125 Hz). A oitava e a nona colunas receberam cerca de 43,28% e 56,72% da potência do tom. Para o sinal janelado, a energia no tempo foi 61,4325004 e a reconstrução espectral foi 61,4324918, com erro relativo de 1,4 × 10⁻⁷. As demais bandas receberam contribuições abaixo da escala do gráfico. O resultado da V3 no primeiro quadro do degrau foi 3,1394362, que corresponde à altura inteira três.
