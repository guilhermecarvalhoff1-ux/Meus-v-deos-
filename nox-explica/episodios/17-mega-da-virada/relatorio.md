# Relatório — NOX EXPLICA #17: Mega da Virada, R$ 1 bilhão e 1 chance em 50 milhões (11/12/2026)

**Tema:** a Mega da Virada 2026 pode pagar ~R$ 1 bilhão, mas uma aposta simples tem 1 chance em 50.063.860. Fato verificável no meio: jogando uma aposta por dia, seriam ~137 mil anos para passar por todas as combinações. "Não confundir": a Mega da Virada não acumula (sem sena, o prêmio vai para a quina). Reviravolta: jogar todas as combinações custaria ~R$ 300 milhões, e em 2025 seis apostas dividiram o prêmio, ~R$ 181 milhões para cada.
**Tipo:** **curiosidade** (matemática/probabilidade) com gancho do momento no **Brasil** (apostas abertas, sorteio em 1º/1/2027). Não é polêmica.
**Vídeo:** `NOX_EXPLICA_17.mp4`, 1080x1920, 30 fps, **48,4 s, SEM VOZ** (tempos estimados). Prévia: `NOX_EXPLICA_17_previa.mp4` (10 s). Legendas: `NOX_EXPLICA_17_legendas.srt` (36). Narração: `narracao.txt` (107 palavras). Roteiro e fontes: `roteiro.md`.

## Como o tema foi escolhido
Busca dos assuntos de 8 a 11/12/2026 (Brasil e mundo). Descartados:
- Fiuk e Andressa Urach com conteúdo adulto (muito comentado): conteúdo sexual.
- Ex-presidente da Gaviões ameaçando famílias de jogadores (inquérito): ameaça/crime, poderia incentivar ataques.
- Fofocas de reality (Corrida das Blogueiras) e "ship" de atores de GTA 6 no Game Awards: sem fato verificável e GTA 6 já foi o #8.
- Mundo: troca de primeiro-ministro em Israel (guerra/política pesada), Fed subindo juros (sem gancho curto), caso Andrew Tate (envolve menor), morte do macaco Punch no Japão (triste, não combina com deboche).
- Pessoa do Ano da Time 2026 (CEO da Anthropic): não usado para evitar conflito de interesse, já que o vídeo é produzido com o Claude, da própria Anthropic.
A Mega da Virada está em alta no Brasil (notícias de 3 a 7/12), tem números confirmados por vários veículos e uma pegadinha clara ("não acumula").

## Checklist (checklist_revisao.md)
- [x] **Duração:** 48,4 s (entre 35 e 50 s). Com a voz real pode passar um pouco de 50 s; continua abaixo de 60 s.
- [x] **Mesmo Nox:** `nox.py` copiado sem alteração (idêntico ao da raiz), poses none, point, raise e cross. Círculo dourado só na abertura e no fim.
- [x] **Terceira pessoa:** "E se Nox comprasse..." e "Nox explica". Nenhum "eu".
- [x] **Falas idênticas ao roteiro:** legendas e `narracao.txt` conferidos por script, mesmas 107 palavras.
- [x] **Números conferidos:** R$ 1 bi, R$ 6, 1º/1 às 11h, 1 em 50.063.860, "não acumula", 6 ganhadores e R$ 181 mi em 2025 têm pelo menos duas fontes (ver `roteiro.md`). 137 mil anos e R$ 300 mi são contas do Nox a partir desses dados (indicadas na tela).
- [x] **Diagramas:** separam "ACUMULA" ✗ × "DIVIDE NA HORA" ✓ e mostram sena (6) → quina (5). Volante, bolinhas e cédulas são genéricos (sem logo da Caixa nem cédula real).
- [~] **Legendas:** no máximo 2 linhas, embaixo, sem cobrir olhos nem diagramas. **A sincronia é estimada** (sem áudio).
- [x] **Destaque e legenda:** destaque no topo, legenda embaixo, nunca no mesmo espaço (conferido em quadros de teste).
- [x] **Música e efeitos:** trilha discreta, efeitos só nas trocas de cena. Sem voz, a trilha fica baixa.
- [x] **Palavrões:** 3 ("50 milhões, porra", "prejuízo do caralho", "alguma merda sem sentido"), todos sobre a situação.
- [x] **Final:** "Achou mais alguma merda sem sentido por aí? Manda nos comentários que Nox explica." + "NOX EXPLICA · MANDA SUA DÚVIDA", sem pedir curtida nem para seguir.

## Pontos para revisar
- **Tema de aposta:** o vídeo não incentiva jogar; mostra que a chance é mínima e que "jogar tudo" dá prejuízo. Mesmo assim, veja se combina com o canal.
- **R$ 1 bilhão é estimativa** da Caixa; o valor final depende da arrecadação. A fala diz "pode pagar".
- **"Prejuízo":** vale mesmo somando quinas e quadras (≈ R$ 4 mi em quinas + quadras de valor pequeno, longe dos ~R$ 119 mi de diferença); detalhe no `roteiro.md`.

## Limitações
- **Sem voz:** o ambiente não tem `edge-tts` nem `faster-whisper`, e a rede bloqueia a instalação de pacotes. Não existe `nox-explica/voz.txt`; o pedido manda usar pt-BR-AntonioNeural nesse caso, mas o `nox-explica/CLAUDE.md` define a voz oficial do Nox como en-US-AndrewMultilingualNeural (+0%, −2Hz), que é a que o `gerar_narracao.py` usa. Para pôr a voz, rode na pasta do episódio:
  `python gerar_narracao.py && python montar_tempos.py && python make.py && python audio.py && ffmpeg -i nox_video.mp4 -i trilha.wav -c:v copy -c:a aac -b:a 192k -shortest NOX_EXPLICA_17.mp4` e gere de novo o `.srt` a partir do `caps.json`.
- **Pronúncia:** "137 mil" e "2025" devem sair por extenso; se a voz ler errado, escreva por extenso só no `narracao.txt`.
- Não foi postado em nenhuma rede social.
