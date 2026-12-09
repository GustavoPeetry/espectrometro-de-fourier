# Auditoria da consolidação

## Inventário e escolha da base

O inventário recursivo de Calculo4 registrou 12.864 arquivos e aproximadamente 1,41 GB. A maior parte era o ambiente Python local (`.venv`, 11.435 arquivos) e a distribuição oficial do fabricante (`attack_shark_original`, 1.350 arquivos). Os 79 arquivos restantes incluíam o artigo, Python, capturas e CSV, um gráfico histórico, áudio, diagnósticos, cópias de perfis e um protótipo de Snake. A Parte 1 foi localizada em Downloads. A Parte 2 de Downloads e a de `output/pdf` tinham o mesmo SHA-256.

| Material original | Papel na consolidação |
| --- | --- |
| `espectrometro.py` | Protótipo inicial de 21 bandas, captura do áudio do sistema e alturas HID. |
| `espectrometro_v2.py`, `espectrometro_v2_1.py`, `espectrometro_v2_2.py` | Experimentos com paleta da tela, cor e seleção de monitores. Retêm 21 bandas e agregação de magnitude. |
| `espectrometro_audio_plus.py` | 21 bandas triangulares, reforço por região, detecção de transientes e referência adaptativa para música. |
| `espectrometro_calculo4.py` | Protótipo didático com 21 faixas lineares ou logarítmicas, magnitude e demonstração de dois tons. É a origem do [gráfico histórico](../recursos/demonstracao-fourier-anterior.png). |
| `espectrometro_x98_v3.py` | Base da Parte 2. Usa 19 bandas físicas e potência por bin normalizada pela energia da janela, preserva estéreo em contrafase e oferece autoteste, tons sintéticos e execução ao vivo sem teclado. |
| Dossiês X98, CSV e capturas USB | Evidência histórica de transporte e de mapeamento visual. As quatro capturas V22 das teclas e os experimentos de perfil e de cor pertencem à investigação de outros modos do teclado. |
| `x98_snake`, pesquisa de firmware, auditoria de perfis e testes de escrita | Projetos e experimentos adjacentes que ficaram na árvore original. |

Os autotestes de V2, V2.1, V2.2, Audio Plus, Cálculo 4, V3 e do leitor de capturas passaram sem acesso ao teclado no ambiente original. A V3 foi escolhida pela correspondência direta com a Parte 2 e pelo mapeamento físico descrito nos registros. O primeiro registro no Git incorpora o programa original. A consolidação disponibiliza as operações de potência e suavização para testes e gráficos, com as mesmas fórmulas, parâmetros e sequência HID.

## Comunicação com o teclado

O modo ao vivo lê o dispositivo de saída WASAPI em PCM de 16 bits. Após a FFT e a suavização, envia uma altura inteira por coluna pelo HID. No modo musical 22, o programa lê a identificação e a configuração atual antes de selecionar o efeito com `0x07`. Cada quadro `0x0D` contém 19 alturas (índices 0–18), dois zeros explícitos e preenchimento com zero. O relatório HID montado pelo aplicativo tem 65 bytes, incluindo o identificador de relatório zero. Ao sair, a V3 tenta apagar as barras e restaurar a configuração de iluminação anterior.

O comentário original dizia que o firmware esperava 21 posições. A captura histórica `v30_testecompleto.pcapng` registra valores também após a posição 20. A consolidação corrige a descrição do que a V3 envia. No ensaio histórico de mapeamento relatado no dossiê de 13/10/2026, os índices 0–18 corresponderam a colunas visíveis e os índices 19–20 não apresentaram resposta visível. A função física das posições adicionais permanece em aberto. O modo do teclado aplica a cor do efeito às barras.

O leitor local `v23_auditoria_passiva.py` filtrou solicitações HID SET_REPORT de configuração (Feature) para a interface 2 e a dupla barramento/endereço dominante. A duração total veio de `capinfos`. A mediana ativa usa intervalos positivos menores que 1 s entre quadros `0x0D` e descreve o tráfego do ensaio histórico. O CSV abaixo mantém somente contagens e estatísticas agregadas. [Dados de tráfego USB histórico](../resultados/usb-historico.csv)

| Evidência | Alcance |
| --- | --- |
| Observação histórica do teclado | 19 colunas visíveis relatadas no dossiê local. |
| Tráfego capturado anteriormente | 2.664 quadros musicais e 7 comandos de configuração no V30. Os quadros têm 64 bytes após o ajuste do identificador de relatório pelo leitor. A mediana ativa foi de 20,483 ms, cerca de 48,8 quadros/s no ensaio do software oficial. |
| Validação desta consolidação | Pacotes formados em um dispositivo simulado e resultados numéricos sintéticos. A coleta histórica mede tráfego USB, sem medir brilho, latência visual ou FPS efetivo da V3. |

## Verificação

A instalação em um ambiente Windows x64 limpo com Python 3.14 passou no `pip check` e nos oito testes de reprodução. Uma comparação em três configurações da V3 e com um ou dois canais reproduziu 270 quadros com os mesmos valores internos, alturas e bytes HID da versão original. A verificação local do WASAPI listou os dispositivos de áudio e abriu o modo sem teclado. Durante a breve execução, a captura de retorno não entregou quadros de áudio.

## Distribuição e dependências

O repositório privado inclui código do projeto, o gráfico histórico, dados agregados, resultados sintéticos e cópias do artigo com contato removido. Instaladores, executáveis e recursos do fabricante, tráfego bruto, dumps, perfis, gravação de áudio de origem não verificada e ambiente virtual ficaram na pasta de origem. A política de licença do código autoral será definida pelo autor.

O `dependencias.txt` instala as dependências pelos canais dos projetos, sem empacotar bibliotecas ou binários. A redistribuição futura de pacotes wheel, bibliotecas compiladas ou código de terceiros deve acompanhar os avisos e condições do pacote e dos componentes incluídos. A tabela documenta as licenças verificadas nos projetos de origem.

| Componente | Origem e termos |
| --- | --- |
| NumPy | BSD de três cláusulas para o projeto principal, com avisos adicionais para componentes incluídos. [Licença e avisos](https://github.com/numpy/numpy/blob/main/LICENSE.txt) |
| Matplotlib | Licença própria baseada na licença PSF e termos para componentes incluídos. [Licença](https://matplotlib.org/stable/project/license.html) |
| PyAudioWPatch | O arquivo de licença do pacote wheel `0.2.12.9` declara Apache 2.0 para a versão derivada. A documentação do pacote também registra a licença MIT do PyAudio original. [Pacote](https://pypi.org/project/PyAudioWPatch/0.2.12.9/) · [Repositório](https://github.com/s0d3s/PyAudioWPatch) |
| hidapi | O binding Cython distribui opções de licença e seus respectivos avisos. [Licença do binding](https://pypi.org/project/hidapi/0.15.0/#license) |
