# ⚠️ TEMA DE POLÊMICA — REVISE ANTES DE POSTAR

# Relatório — NOX EXPLICA #13: picanha × grilo e o Plano Clima (2/12/2026)

**Tema:** a polêmica "o governo quer trocar picanha por grilo", que cresceu nas redes a partir de 30/11. O vídeo mostra o que o Plano Clima de fato diz: uma ação para apoiar até 720 pequenos produtores de proteínas alternativas (inclusive insetos) até 2030. Também traz a negativa do governo, a crítica da oposição (um trecho fala em consumo excessivo de carne vermelha) e o fato de que esse trecho não tem meta de corte. Fato verificável no meio: segundo a FAO/ONU, cerca de 2 bilhões de pessoas já comem insetos, e no Brasil existe farofa de içá. Reviravolta: o plano é público desde março e só virou meme agora.
**Tipo:** **polêmica (Brasil)**, política e alimentação.
**Vídeo:** `NOX_EXPLICA_13.mp4`, 1080x1920, 30 fps, **54,6 s, SEM VOZ** (tempos estimados). Prévia: `NOX_EXPLICA_13_previa.mp4` (10 s). Legendas: `NOX_EXPLICA_13_legendas.srt` (40 legendas). Narração: `narracao.txt` (116 palavras).

## Pontos sensíveis
- **Política partidária.** O assunto opõe governo e oposição. O vídeo não cita nomes de políticos nem de partidos, só "o governo" e "os críticos". Os dois lados aparecem na mesma balança, com o mesmo tamanho e uma cor neutra para cada (azul e vermelho). O Nox não diz quem está certo. A conclusão fica no fato: apoiar produtor não é obrigar ninguém a comer, e o trecho sobre carne existe, mas não tem meta de corte.
- **"Trecho sobre carne vermelha demais".** Band, Folha do Acre e Revista Oeste dizem que o plano cita consumo excessivo de carne vermelha. O Metrópoles e a Secom dizem que o trecho está em outro plano setorial (Segurança Alimentar), é um diagnóstico com dados da POF e da EAT-Lancet, e não tem meta de redução. O vídeo diz só "um trecho sobre carne vermelha demais... mas sem meta de corte", o que é compatível com as duas versões. **Não li o PDF oficial do plano**: a confirmação vem da imprensa e da nota da Secom.
- **Fontes.** O Metrópoles é a fonte mais completa. HNT e Juruá só republicam o texto dele. A confirmação independente vem do ND+ (plano de março, lista de proteínas, sem troca obrigatória) e do TV Sim Brasil (720 empreendimentos até 2030, nota da Secom). O número 720 aparece em Metrópoles e TV Sim Brasil, e também na Folha de Patrocínio (manchete). Band e Notícias Agrícolas não abriram, então só usei as manchetes.
- **Palavrões.** São três: "treta do caralho", "porra, nem é novidade" e "essa merda toda". Todos se referem à situação e à repercussão, nunca a pessoas, partidos ou ao público.
- **Status.** A ação é uma proposição. A venda de insetos para consumo humano depende da Anvisa. O vídeo não diz que já existe nem que vai para a merenda.
- **Validade.** Assunto quente. Se o governo mudar o texto ou surgir fato novo, confira antes de postar.

## Como o tema foi escolhido
Busca dos assuntos de 30/11 a 2/12 (Brasil e mundo). Descartados:
- Zé Felipe × Karoline Lima (posts racistas): acusação envolvendo pessoa específica e briga de celebridades.
- Polêmica do filho da Ivete em campeonato: envolve um jovem e briga pessoal.
- Rivalidade na "Corrida das Blogueiras": fofoca, sem fato a explicar.
- Notícias internacionais do dia: guerras e ataques com vítimas, vetados.
"Picanha × grilo" tem documentação em vários veículos, um gancho absurdo, um fato verificável (2 bilhões de pessoas comem inseto) e uma pegadinha clara: apoiar produção não é mandar comer.

## Checklist (checklist_revisao.md)
- [~] Duração: 54,6 s estimados. Está dentro do pedido (40 a 55 s) e abaixo do máximo de 60 s, mas 4,6 s acima do ideal de 35 a 50 s do CLAUDE.md. Com voz real, pode mudar. Se a voz ficar longa, dá para cortar "Feijão, cogumelo, peixe... e inseto." ou "Detalhe:".
- [x] Mesmo Nox (`nox.py` copiado sem alteração), com as poses none, point, raise e cross. O círculo dourado aparece só na abertura e no fim.
- [x] Autorreferência em terceira pessoa ("Nox resume", "Nox explica").
- [x] Falas idênticas ao roteiro: legendas × `narracao.txt` conferidas por script, 116 palavras, sem diferença.
- [x] Números conferidos: 720 empreendimentos, 2030, março de 2026, cerca de 2 bilhões (FAO 2013).
- [x] Os diagramas separam os conceitos: "APOIAR PRODUTOR ≠ MANDAR COMER", balança governo × críticos e carimbo "SEM META DE CORTE".
- [~] Legendas com no máximo 2 linhas, embaixo, sem cobrir os olhos nem os diagramas. **A sincronia é estimada** (sem áudio), não palavra por palavra.
- [x] Destaque no topo e legenda embaixo, sem sobreposição. Na cena 5, os calendários somem antes de "NOX EXPLICA".
- [x] Música discreta e efeitos só nas trocas de cena. Sem voz, a trilha fica baixa.
- [x] Palavrões: 3, todos sobre a situação.
- [x] Termina no convite "Tem outra treta pra entender? Manda nos comentários que Nox explica." + "NOX EXPLICA · MANDA SUA DÚVIDA", sem pedir curtida nem para seguir.
- [x] Sem fotos, vídeos ou logos reais: picanha, grilo, globo, formigas e documento são desenhos genéricos.

## Limitações
- **Sem voz:** o ambiente não tem `edge-tts` nem `faster-whisper`, e a rede bloqueia a instalação de pacotes. O vídeo foi renderizado com tempos estimados (2,6 palavras/s). Não existe `nox-explica/voz.txt`. O pedido diz para usar pt-BR-AntonioNeural nesse caso, mas `nox-explica/CLAUDE.md` define a voz oficial do Nox como en-US-AndrewMultilingualNeural (+0%, −2Hz), e é ela que o `gerar_narracao.py` usa. Para colocar a voz, rode na pasta do episódio:
  `python gerar_narracao.py && python montar_tempos.py && python make.py && python audio.py && ffmpeg -i nox_video.mp4 -i trilha.wav -c:v copy -c:a aac -b:a 192k -shortest NOX_EXPLICA_13.mp4`. Depois, gere de novo o `.srt` a partir do `caps.json`.
- Pronúncia: "içá" e "720" podem precisar de ajuste na voz ("setecentos e vinte").
- Não foi postado em nenhuma rede social.
