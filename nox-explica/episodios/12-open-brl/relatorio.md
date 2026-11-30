# Relatório — NOX EXPLICA #12: Open BRL, a cripto dos bancos que vale um real (30/11/2026)

**Tema:** a B3 e seis instituições financeiras anunciaram em 27/11 a Open BRL, uma stablecoin em que cada token vale R$ 1 e pode ser trocado de volta. Ela vai servir para pagar ativos digitais dentro da bolsa, com previsão de início no 1º trimestre de 2027. Na cena "não confundir", o vídeo mostra que stablecoin não é bitcoin (o preço fica parado) e que a Open BRL não é o Drex, o projeto do Banco Central, que foi adiado.
**Tipo:** assunto do momento (Brasil, economia/tecnologia). **Não é polêmica.**
**Vídeo:** `NOX_EXPLICA_12.mp4`, 1080x1920, 30 fps, **52,3 s, SEM VOZ** (tempos estimados). Prévia: `NOX_EXPLICA_12_previa.mp4` (10 s). Legendas: `NOX_EXPLICA_12_legendas.srt` (39 legendas). Narração: `narracao.txt` (111 palavras).

## Pontos de atenção
- **Não é recomendação de investimento.** O vídeo não diz para comprar nada e deixa claro que a moeda ainda não é para o cliente comum.
- **Reservas:** as fontes divergem. O Brazil Journal fala em títulos públicos e caixa, o Valor (via CoinMarketCap) em R$ 1 depositado e o The Investor diz que a carteira "não foi detalhada". Por isso o vídeo diz só "vale um real, ida e volta", que todas as fontes confirmam.
- **Drex "adiado":** o Brazil Journal diz que o BC está adiando o Drex. O The Investor diz que a blockchain do Drex foi desligada em nov/2025, sem data para voltar, e que o BC afirma que o projeto "segue prioritário". "Adiado" é a forma mais neutra; o vídeo não diz "cancelado".
- **Nomes e logos:** "B3" aparece só como texto, sem logo. Os seis bancos não são citados na tela ("+ 6 instituições"), e prédios e moedas são ícones genéricos. A cédula de R$ 1 é um desenho simples, não a cédula real.
- **Validade:** é um anúncio. Regras, governança e preço ainda dependem de um comitê que nem foi formado. Se algo mudar antes da postagem, confira.

## Como o tema foi escolhido
Busca dos assuntos de 27 a 30/11 (Brasil e mundo). Descartados:
- Acusação de internautas envolvendo Simone e Simaria: briga de família e acusação sem confirmação.
- Polêmica sobre a dieta de Bolsonaro e Michelle: política partidária e saúde de pessoa específica.
- Live de ex-ídolo do Corinthians ("gosto de bater"): possível violência, vetado.
- Ataques e mortes (Gaza, Afeganistão, Mianmar), mina no Estreito de Ormuz: tragédias e guerra, vetados.
- OpenAI × Apple (processos): disputa judicial entre empresas, com acusações ainda não julgadas e pouco apelo no Brasil.
- Black Friday: já foi tema do #10.
- Notícia de aposentadoria do Barroso no STF: o portal parecia reciclar conteúdo antigo e não foi possível confirmar.
A Open BRL foi noticiada entre 27 e 30/11 por vários veículos e tem um gancho absurdo ("cripto que vale exatamente um real") com uma pegadinha clara (stablecoin ≠ bitcoin ≠ Drex).

## Fontes (cada dado em 2 ou mais)
- Anúncio em 27/11, B3 + 6 instituições: Brazil Journal, The Investor, BlockTrends, BM&C.
- 1 token = R$ 1, com conversão de volta: The Investor, CoinMarketCap/Valor, Brazil Journal.
- Uso para liquidar ativos digitais/tokenizados na B3: todas as cinco.
- Previsão para o 1º tri/2027: Brazil Journal, CoinMarketCap/Valor, BlockTrends.
- Sem oferta anunciada ao varejo: BM&C, The Investor, CoinMarketCap/Valor.
- Drex adiado: Brazil Journal, The Investor.
Os links estão em `roteiro.md`.

## Checklist (checklist_revisao.md)
- [~] Duração: 52,3 s estimados. Está abaixo do máximo de 60 s e dentro da faixa do pedido (40 a 55 s), mas 2,3 s acima do ideal de 35 a 50 s do CLAUDE.md. Com a voz real, pode mudar.
- [x] Mesmo Nox (`nox.py` copiado sem alteração), com as poses none, point, raise e cross. O círculo dourado aparece só na abertura e no fim.
- [x] Autorreferência em terceira pessoa ("Nox resume", "Nox explica").
- [x] Legendas iguais à `narracao.txt`. Conferido por script: idênticas, 111 palavras.
- [x] Números conferidos: 27/11, 6 instituições, R$ 1 por token, 1º tri 2027.
- [x] Os diagramas separam os conceitos: linha que sobe e desce (bitcoin) × linha reta em R$ 1 (stablecoin), e o painel "DREX ≠ OPEN BRL".
- [~] Legendas com no máximo 2 linhas, embaixo, sem cobrir olhos nem diagramas. **A sincronia é estimada** (sem áudio), não palavra por palavra.
- [x] Destaque no topo e legenda embaixo, sem sobreposição. Na cena 5, a equação "R$ 1 = R$ 1" some antes de "NOX EXPLICA".
- [x] Música discreta e efeitos só nas trocas de cena. Sem voz, a trilha fica em volume baixo.
- [x] Palavrões: 3 (porra, caralho, merda), todos sobre a situação, sem ofensa a pessoas, bancos ou instituições.
- [x] Termina no convite "Achou mais alguma merda sem sentido por aí? Manda nos comentários que Nox explica." + "NOX EXPLICA · MANDA SUA DÚVIDA", sem pedir curtida nem para seguir.
- [x] Sem fotos ou logos reais.

## Limitações
- **Sem voz:** este ambiente não tem `edge-tts` nem `faster-whisper`, e a rede bloqueia a instalação de pacotes. O vídeo foi renderizado com tempos estimados. Não existe `voz.txt`. A voz oficial em `nox-explica/CLAUDE.md` é en-US-AndrewMultilingualNeural (+0%, −2Hz), e é ela que o `gerar_narracao.py` usa. Para colocar a voz, rode na pasta do episódio:
  `python gerar_narracao.py && python montar_tempos.py && python make.py && python audio.py && ffmpeg -i nox_video.mp4 -i trilha.wav -c:v copy -c:a aac -b:a 192k -shortest NOX_EXPLICA_12.mp4`. Depois, gere de novo o `.srt` a partir do `caps.json`.
- Pronúncia: "Open BRL" e "B3" podem soar estranhos na voz. Se for o caso, escreva "Open bê-erre-éle" e "bê três" só na `narracao.txt`. O `montar_tempos.py` vai apontar diferença nessas legendas; ajuste à mão.
- Não foi postado em nenhuma rede social.
