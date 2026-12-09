# Relatório — NOX EXPLICA #16: o buraco no ozônio do tamanho de três Brasis (9/12/2026)

**Tema:** o buraco na camada de ozônio de 2026 chegou a ~27 milhões de km² (mais de três Brasis), um dos maiores já medidos, e fechou em 5/12/2026. Fato verificável no meio: espremida ao nível do mar, a camada inteira teria ~3 mm. "Não confundir": não é buraco de verdade, e o tamanho grande foi o vórtice polar, não piora. Reviravolta: o CFC foi banido no mundo inteiro e a camada está se recuperando, mas só lá por 2066.
**Tipo:** **curiosidade** (ciência/meio ambiente) com gancho do momento (notícia de 5 a 8/12, mundo). Não é polêmica.
**Vídeo:** `NOX_EXPLICA_16.mp4`, 1080x1920, 30 fps, **49,2 s, SEM VOZ** (tempos estimados). Prévia: `NOX_EXPLICA_16_previa.mp4` (10 s). Legendas: `NOX_EXPLICA_16_legendas.srt` (34). Narração: `narracao.txt` (110 palavras). Roteiro e fontes: `roteiro.md`.

## Como o tema foi escolhido
Busca dos assuntos de 6 a 9/12/2026 (Brasil e mundo). Descartados:
- Letitia Wright x brasileiros na CCXP (cobranças sobre vacina, Zé Gotinha virou meme): muito comentado, mas o vídeo poderia alimentar mais ataques de fãs a uma pessoa.
- Papel higiênico campeão de unidades na Black Friday do Mercado Livre: fora da janela de 3 dias (27/11), virou briga política (Flávio Bolsonaro), e a Black Friday já foi tema do #10.
- Ajuste fiscal, vaga no STF, caso Banco Master, lei sobre edições da Bíblia: política/religião pesada, sem gancho curto.
- Nigéria, Sudão, Indonésia, Golfo Pérsico: têm vítimas.
- Fofocas e boatos de futebol: sem confirmação.
O ozônio tem dado fresco (Copernicus, 5/12), números confirmados em várias fontes, gancho visual forte ("três Brasis") e pegadinha clara.

## Checklist (checklist_revisao.md)
- [x] **Duração:** 49,2 s (entre 35 e 50 s). Com a voz real pode passar um pouco de 50 s (a voz do Nox costuma ser mais lenta que a estimativa); continua abaixo de 60 s.
- [x] **Mesmo Nox:** `nox.py` foi copiado sem alteração (idêntico ao da raiz), poses none, point, raise e cross. O círculo dourado aparece só na abertura e no fim.
- [x] **Terceira pessoa:** a única autorreferência é "Nox explica".
- [x] **Falas idênticas ao roteiro:** legendas e `narracao.txt` conferidos por script, sem diferença.
- [x] **Números conferidos:** 27 milhões de km², 3 Brasis, 5/12, 3 mm, 220 DU, 2066 e "3º maior desde 1979 (Copernicus)" têm pelo menos duas fontes (ver `roteiro.md`). A fala diz "um dos maiores" porque a NASA o põe em 7º (pela média de setembro/outubro) e o Copernicus em 3º (pelo pico).
- [x] **Diagramas:** separam os conceitos: "BURACO DE VERDADE" ✗ × "OZÔNIO FININHO" ✓; "GRANDE ≠ PIOROU"; o UV para na camada ("OZÔNIO ABSORVE"), não é refletido.
- [~] **Legendas:** no máximo 2 linhas, embaixo, sem cobrir os olhos nem os diagramas. **A sincronia é estimada** (sem áudio).
- [x] **Destaque e legenda:** destaque no topo, legenda embaixo, nunca no mesmo espaço (conferido em quadros a cada 4 s).
- [x] **Música e efeitos:** trilha discreta, efeitos só nas trocas de cena. Sem voz, a trilha fica baixa.
- [x] **Palavrões:** 3 ("três Brasis, porra", "3 milímetros, caralho", "alguma merda sem sentido"), todos sobre a situação.
- [x] **Final:** "Achou mais alguma merda sem sentido por aí? Manda nos comentários que Nox explica." + "NOX EXPLICA · MANDA SUA DÚVIDA", sem pedir curtida nem para seguir.

## Limitações
- **Sem voz:** o ambiente não tem `edge-tts` nem `faster-whisper`, e a rede bloqueia a instalação de pacotes. Não existe `nox-explica/voz.txt`; o pedido manda usar pt-BR-AntonioNeural nesse caso, mas o `nox-explica/CLAUDE.md` define a voz oficial do Nox como en-US-AndrewMultilingualNeural (+0%, −2Hz), que é a que o `gerar_narracao.py` usa. Para pôr a voz, rode na pasta do episódio:
  `python gerar_narracao.py && python montar_tempos.py && python make.py && python audio.py && ffmpeg -i nox_video.mp4 -i trilha.wav -c:v copy -c:a aac -b:a 192k -shortest NOX_EXPLICA_16.mp4` e gere de novo o `.srt` a partir do `caps.json`.
- **Pronúncia:** "CFC" pode sair em inglês; se sair, escreva "cê éfe cê" só no `narracao.txt` e junte à mão no `falas_tempos.json`. "2066" deve sair "dois mil e sessenta e seis".
- **Ranking diferente entre agências** (3º no Copernicus, 7º na NASA): por isso a fala é "um dos maiores" e o card cita a fonte.
- O "fechou em 5/12" vem do Copernicus; os outros veículos repetem o comunicado dele (a NASA ainda não tinha publicado o fechamento nas fontes achadas).
- Não foi postado em nenhuma rede social.
