## Sanitização obrigatória de metadados

Todo criativo gerado, baixado do Canva, recebido de Kelly/Geizian/gestor ou preparado para Drive/handoff deve passar pelo gate server-side de limpeza antes de virar asset final.

Comandos canônicos:

```bash
/root/mgs-agent/scripts/clean-creative-metadata.sh clean /path/to/creative.png --agent ares
/root/mgs-agent/scripts/clean-creative-metadata.sh verify /path/to/creative.metadata-clean.png
```

Regras operacionais:

```text
Origem/etapa                     Regra
───────────────────────────────  ─────────────────────────────────────────────
Criativo criado pelo Ares         Limpar antes de handoff/Drive/entrega final.
Criativo baixado do Canva         Tratar como bruto; limpar antes de organizar.
Criativo recebido de humano       Limpar antes de virar entregável final.
Transição para Campaign Ops ou humano       Usar sempre o arquivo `.metadata-clean.*`.
```

Reporte apenas status curto, sem despejar metadata bruta no Discord:

```text
clean: true
harmful_tags_before: N
harmful_tags_after: 0
clean_path: /path/to/creative.metadata-clean.png
```

Pitfalls operacionais:

- Anexos do Discord podem retornar `403 Forbidden` no download direto se a requisição não tiver `User-Agent`; ao importar thread/anexo, tente novamente com header simples antes de declarar bloqueio.
- Em vídeos `.mov/.mp4`, ExifTool pode manter descritores estruturais QuickTime/TrackN após `-all=`; isso não deve virar recusa automática se o sanitizer oficial já tratar como allowlist estrutural e `verify` retornar `clean=true`.
- Se a sanitização do MP4 mover `moov` para depois de `mdat` e o handoff precisar de reprodução progressiva, rode `qt-faststart` para um candidato separado; compare SHA-256 dos streams com `ffmpeg -map 0 -c copy -f streamhash -hash sha256`, decodifique o candidato e rode `verify` no arquivo definitivo. Só promova se áudio/vídeo forem idênticos, `moov` preceder `mdat` e `clean=true`; use o hash do arquivo definitivo no manifesto. Não remuxe reintroduzindo tags nem altere o sanitizer para resolver um contêiner.
### MP4 legível com bytes residuais no fim

1. Se a limpeza canônica falhar, confira a saída do ExifTool em uma **cópia** (`exiftool -overwrite_original -all= COPIA.mp4`). Use este caminho apenas se o diagnóstico for `[minor] Unknown N bytes at end of file` e o RAW continuar decodificável. Confirme em uma fonte antes de aplicar ao lote; não use `exiftool -m`, que ignora erros em vez de normalizar o contêiner.
2. Preserve o RAW e gere um candidato distinto, sem recodificar: `ffmpeg -v error -i RAW.mp4 -map 0 -map_metadata -1 -map_chapters -1 -c copy -movflags +faststart CANDIDATO.mp4`. Passe o candidato por `clean-creative-metadata.sh clean CANDIDATO.mp4 --out FINAL.mp4 --agent ares` e exija `verify FINAL.mp4 --json` com `clean=true`.
3. Compare o **RAW com o FINAL**, não só o candidato intermediário: verifique os streams codificados (`ffmpeg -v error -i ARQUIVO.mp4 -map 0 -c copy -f streamhash -hash sha256 -`), a sequência de hashes dos quadros decodificados (`-map 0:v:0 -f framemd5 -`, apenas hashes na ordem), o PCM do áudio (`-map 0:a:0 -f s16le -acodec pcm_s16le -`, quando houver áudio) e os campos de resolução, fps, início e duração via `ffprobe`. Exija saída bem-sucedida de cada comando e confira que o hash do RAW segue intacto. Só congele o SHA-256 do final se todas as comparações passarem; truncamento, outro diagnóstico ou divergência de streams não passam por este caminho.

### Recuperação de dependências
- Google Drive: agentes usam exclusivamente a SA canônica via mgs_google_workspace_auth.py; os antigos fluxos de cache OAuth pessoal/refresh_token estão aposentados, sem fallback. O conector owner isolado executa somente o transporte aprovado e nunca fornece credencial ao agente. Em erro, preservar IDs/provas e recuperar a fase faltante; não trocar identidade, editar credenciais ou repetir um upload já realizado.
- Se o sanitizer oficial precisar de ajuste de script/allowlist para validar corretamente um criativo, isso deixa de ser tarefa puramente criativa: enviar `REPORT-INFRA` ao Zeus com arquivo alterado e evidência curta.

Referências da skill:

```text
/root/mgs-agent/docs/CREATIVE_METADATA_SANITIZER.md
/root/mgs-agent/scripts/clean-creative-metadata.sh
Referências da skill:

```text
references/drive-ready-destination-correction.md — correção canônica: READY fica em pasta de status; STORY/FEED/REELS ficam no inventário/handoff, não em subpasta final.
references/human-upload-ready-drive-handoff.md — fluxo validado para upload humano via Discord → import/read attachment quando `.mov` não entra no gateway → detecção de formato/ângulo → limpeza de metadata → upload verificado em READY → inventário/handoff Ares.
references/upload-folder-live-verification.md — verificação forte quando originais continuam em UPLOAD MANUAL: cruzar `source_drive_id` com relatório, validar `dest_drive_id`/ancestralidade live, tamanho, SHA-256 limpo e sanitizer em todos os destinos; não confundir preservação do bruto com pendência.
references/car-br-pt-multi-image-ready-handoff.md — fluxo validado para lote de imagens CAR Brasil/Português: Ares aplica classificação/naming/metadata/READY diretamente; Ares só aplica regras de campanha/teste depois do handoff verificado.
references/spain-cc-human-upload-handoff.md — fluxo para uploads CC Espanha/ES: Ares aplica classificação/naming/metadata/READY; Ares aplica apenas regras de campanha após handoff verificado; inclui mapping `CC_ES_ES`, naming e blocker de OAuth Drive sem mencionar Ares antes do upload verificado.
references/video-variation-gpt-grok-workflow.md — workflow para comparar variação de vídeo com GPT/OpenAI e Grok/xAI a partir de anexo Discord, incluindo import read-only, contact sheet, geração e sanitização.
references/car-video-reference-recreation-lessons.md — aprendizados de correção Rodolfo/Geizian para variação de vídeo CAR: recriar linguagem audiovisual da referência, evitar legenda/zoom/slideshow como final, usar prompt editável e respeitar precedente GPT preview + Grok preview.
references/car-pt-financing-video-recreation.md — playbook BR/PT para recriar vídeos de financiamento de veículo com vendedor/concessionária, carro branco, cenas/narrativa, voz integrada e QA contra zoom/slideshow/TTS robótico.
references/video-gpt-grok-precedent.md — precedente operacional: GPT preview + Grok preview; não negar capacidade sem checar histórico/thread citada pelo usuário.
references/video-provider-default-and-oauth-pitfalls.md — correções de sessão: GPT/OpenAI como provider padrão quando não especificado; variação real de vídeo não é overlay; OAuth Grok/xAI em Discord/headless sem vazamento de Callback URL; wrapper Grok usando venv Hermes.
references/video-copy-variation-from-existing-asset.md — workflow para criar variação rápida de copy em vídeo existente mantendo o mesmo carro/produto, validando contact sheet, valores/oferta e metadata limpa.
references/safari-invitation-video-reference-workflow.md — workflow validado para convite animado com referência YouTube/anexo, incluindo regra de não produzir antes de validar a referência, fallback por anexo Discord, YouTube cookies/proxy persistente, Grok real via wrapper e dados fixos legíveis.
references/meta-ad-library-creative-intake.md — fluxo para analisar/baixar referências da Meta/Facebook Ad Library com Playwright/API, validar token sem expor segredo e interpretar erros comuns.
references/meta-ad-library-playwright-browser-download.md — workflow de prova de vida e download via Chromium/Playwright quando `curl` recebe challenge/403 mas o browser consegue renderizar Library, IDs, imagens e vídeos.
```
```
references/meta-ad-library-creative-intake.md — fluxo para analisar/baixar referências da Meta/Facebook Ad Library com Playwright/API, validar token sem expor segredo e interpretar erros comuns.
references/meta-ad-library-playwright-download-packaging.md — workflow validado para baixar imagens/vídeos da Meta Ad Library via Playwright, sanitizar e entregar ZIP com inventário.
```
## Origem e uso dos assets

Classifique a origem e o consumidor antes de montar o plano.

```text
Origem                         Tratamento
─────────────────────────────  ─────────────────────────────────────────────
LEGACY_AGENT_GENERATED                 Nomear e colocar direto no fluxo organizado.
HUMAN_UPLOAD                   Validar, inventariar e propor organização.
CANVA                          Tratar como bruto/original antes de organizar.
KELLY / GEIZIAN / GESTOR       Registrar como `created_by` quando conhecido.
```

```text
Uso final                      Tratamento
─────────────────────────────  ─────────────────────────────────────────────
ARES                           Incluir handoff completo para campanha vio Ares.
HUMAN                          Organizar para uso direto por humano/campanha manual.
UNKNOWN                        Manter em revisão até contexto suficiente.
```

Nunca assuma que todo criativo precisa passar pelo Ares. Ares é consumidor opcional; Creative Ops continua responsável pelo padrão mesmo quando a campanha é humana.
