# ⚠️ TEMA DE POLÊMICA — REVISE ANTES DE POSTAR

# Relatório — NOX EXPLICA #15: a Estátua da Liberdade da Havan em São Luís (7/12/2026)

**Tema:** o Ministério Público do Maranhão quer que a Havan tire licença específica para a réplica de 35 m da Estátua da Liberdade em São Luís (ou a retire) e pede R$ 500 mil de dano moral coletivo. Luciano Hang ameaçou fechar a loja, e a prefeitura pediu à Justiça que encerre a ação. Fato verificável no meio: a estátua original foi feita na França e foi para os EUA de navio, em mais de 200 caixas (1885). Reviravolta: o MP não pediu para fechar a loja. Quem fala em fechar é a própria Havan, e nada foi julgado.
**Tipo:** **polêmica (Brasil)**: disputa judicial/urbanística com empresa e prefeitura.
**Vídeo:** `NOX_EXPLICA_15.mp4`, 1080x1920, 30 fps, **47,6 s, SEM VOZ** (tempos estimados). Prévia: `NOX_EXPLICA_15_previa.mp4` (10 s). Legendas: `NOX_EXPLICA_15_legendas.srt` (34). Narração: `narracao.txt` (103 palavras).

## Pontos sensíveis
- **Pessoa pública com perfil político.** Luciano Hang é empresário conhecido e envolvido em política. O vídeo não diz o nome dele, só "a Havan", e não usa as falas dele contra a cidade (ele disse que os moradores deviam "viver de Bolsa Família..." e chamou o cenário de "Cubaquistão"). Também não cita o promotor, o coletivo #AquiNão nem o governador eleito.
- **Não é caso criminal.** É ação civil pública sobre licença urbanística. Ninguém é acusado de crime. O vídeo fala em "licença", "regularizar ou tirar" e "nem foi julgada".
- **"Pode fechar uma loja" (gancho).** É a ameaça da empresa, como dizem as manchetes ("Hang ameaça fechar"). A cena 4 deixa claro que o MP não pede isso. Se achar o gancho forte demais, troque por "...está fazendo a Havan ameaçar fechar uma loja".
- **"Ela é propaganda".** É a tese do MP, baseada num laudo da Uema. Aparece como "o Ministério Público diz", e o contraponto da Havan vem com o mesmo peso na balança.
- **Prefeitura.** Aparece só no card "PREFEITURA: PEDIU FIM DA AÇÃO" (não está na fala).
- **Validade.** Hang marcou 10/1/2027 como prazo e 11/1 para começar o fechamento. A audiência de conciliação é em 28/1/2027. Se houver decisão ou acordo antes da postagem, ajuste o "nem foi julgada". O Brazil Journal cita "decisão prevista para 10 de janeiro", enquanto CNN, NN1 e Congresso em Foco citam a audiência de 28/1. Por isso o vídeo não diz data.
- **Palavrões.** São três: "que porra é essa?", "nem é americana, caralho" e "essa merda nem foi julgada". Todos sobre a situação.
- Sem fotos nem logos: a estátua é um desenho genérico (o monumento é de domínio público), e a loja é um galpão genérico escrito "LOJA". O nome "Havan" só aparece em texto simples.

## Como o tema foi escolhido
Busca dos assuntos de 4 a 7/12/2026. Descartados:
- Lei da Dosimetria no STF, eleição na Câmara, ajuste fiscal: política pesada, sem gancho curto.
- Decoração de Natal de SP (R$ 19,7 mi, inquérito do MP-SP): envolve investigação de pessoas, ainda sem conclusão.
- Ataques na Ucrânia, Oriente Médio, Paquistão, execução nos EUA, queimadas em Santarém: têm vítimas.
- Morte de Warren Buffett e caso Nvidia/Capitol Hill: pouco ligados ao público brasileiro ou mal documentados nas fontes achadas.
A estátua de São Luís tem quatro veículos confirmando os fatos, é leve (licença, não crime), tem fato verificável curioso (a original é francesa) e pegadinha clara (MP ≠ quem quer fechar a loja).

## Checklist (checklist_revisao.md)
- [x] **Duração:** 47,6 s (entre 35 e 50 s).
- [x] **Mesmo Nox:** `nox.py` foi copiado sem alteração, com as poses none, point, raise e cross. O círculo dourado aparece só na abertura e no fim.
- [x] **Terceira pessoa:** a única autorreferência é "Nox explica".
- [x] **Falas idênticas ao roteiro:** as legendas e o `narracao.txt` foram conferidos por script, sem diferença.
- [x] **Números conferidos:** 35 m, R$ 500 mil, mais de 200 caixas, 1885 e França têm pelo menos duas fontes cada (ver `roteiro.md`).
- [x] **Diagramas:** separam os conceitos: "MP PEDE: LICENÇA OU RETIRADA ≠ FECHAR A LOJA", balança MP × Havan do mesmo tamanho, "AINDA NÃO JULGADO".
- [~] **Legendas:** no máximo 2 linhas, embaixo, sem cobrir os olhos nem os diagramas. **A sincronia é estimada** (sem áudio).
- [x] **Destaque e legenda:** destaque no topo, legenda embaixo, nunca no mesmo espaço. Conferido em quadros a cada 4 s.
- [x] **Música e efeitos:** trilha discreta, efeitos só nas trocas de cena. Sem voz, a trilha fica baixa.
- [x] **Palavrões:** 3, todos sobre a situação.
- [x] **Final:** "Tem outra treta pra entender? Manda nos comentários que Nox explica." + "NOX EXPLICA · MANDA SUA DÚVIDA", sem pedir curtida nem para seguir.

## Limitações
- **Sem voz:** o ambiente não tem `edge-tts` nem `faster-whisper`, e a rede bloqueia a instalação de pacotes. Não existe `nox-explica/voz.txt`. O pedido manda usar pt-BR-AntonioNeural nesse caso, mas o `nox-explica/CLAUDE.md` define a voz oficial do Nox como en-US-AndrewMultilingualNeural (+0%, −2Hz), e é ela que o `gerar_narracao.py` usa. Para pôr a voz, rode na pasta do episódio:
  `python gerar_narracao.py && python montar_tempos.py && python make.py && python audio.py && ffmpeg -i nox_video.mp4 -i trilha.wav -c:v copy -c:a aac -b:a 192k -shortest NOX_EXPLICA_15.mp4`. Depois, gere de novo o `.srt` a partir do `caps.json`.
- **Pronúncia:** "MP" pode sair em inglês. Se sair, escreva "eme pê" só no `narracao.txt` (a legenda continua "MP"; o `montar_tempos.py` vai acusar a diferença, então junte as duas palavras à mão).
- As páginas da Revista Oeste e da Britannica não abriram. Os fatos foram confirmados nas outras fontes listadas.
- Não foi postado em nenhuma rede social.
