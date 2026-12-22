## Transição Creative Ops → Campaign Ops

Ares é dono das duas etapas. Não existe handoff entre agentes: a passagem ocorre quando o inventário compartilhado recebe evidência suficiente para Campaign Ops avaliar o asset.

## Gate de entrada em Campaign Ops

Campos mínimos:

```text
asset_id
original_filename
canonical_filename
source_manager
requested_by
created_by
vertical
country
language
strategy
format
angle
p_orient
source_drive_id
asset_drive_id
metadata_clean
status
reservation_status
ares_eligible
used_by
campaign_owner
notes
```

Para upload de gestor, o padrão inicial é:

```text
reservation_status = RESERVADO_PELO_GESTOR
ares_eligible = false
```

O asset só pode ficar elegível quando:

- o gestor informar que não utilizou e não utilizará;
- Rodolfo/Geizian/operação liberar expressamente;
- a conciliação Meta × Drive não encontrar uso e houver evidência suficiente;
- houver decisão expressa de reteste.

Silêncio do gestor nunca libera. `01_READY` não significa “nunca utilizado”.

## Conciliação antes da seleção

Antes de selecionar o asset para teste/campanha:

1. Ler candidatos tecnicamente prontos. Se a origem for corrigida ou informada por captura de tela, executar primeiro a checagem abaixo, sem reservar os candidatos antigos nem novos.
2. Consultar a conta Meta real e o histórico relevante.
3. Cruzar, quando disponíveis:
   - `ad_id`;
   - `creative_id`;
   - `image_hash` ou `video_id`;
   - `effective_object_story_id`;
   - original → tratado;
   - checksums e fingerprint perceptual/visual;
   - conta, campanha, gestor e estratégia.
4. Marcar como inelegível tudo que estiver reservado, rodando, `TESTING`, `WINNER` ou bloqueado. `TESTED` permanece inelegível por padrão; só retorna ao pool com decisão expressa de reteste, `retest_eligible=true`, histórico de tentativas preservado e conciliação confirmando ausência de uso ativo.
5. Reservar os escolhidos antes do write.
6. Repetir a conferência imediatamente antes de publicar, pois gestores podem agir entre análise e execução.

Renomeação, reexportação ou limpeza de metadata pode mudar hash/ID. Por isso, nome do anúncio/arquivo é auxiliar; a decisão usa IDs/hashes/linhagem/comparação visual.

## Correção da origem de criativos em campanha

1. Leia a mensagem original e o complemento autenticado. Use a captura para extrair nomes e caminho visível, não como prova do parent, de quais arquivos entram em cada grupo ou de mudança da oferta. Mantenha o mesmo request e preserve o histórico da seleção anterior.
2. Resolva a pasta pelo `ares_manager_storage_standard.py resolve --operation <OP> --format <IMG|VID> --manager <gestor>` (adicione `--state used` para a pasta Usados quando ela fizer parte da conciliação). No acervo de 30 TB, abra `ares_archive_storage.drive()` em leitura, valide o caminho com `ares_archive_locations.stock_parent(d, folder_id)` e filtre `d.listing(folder_id)` pelos nomes literais indicados. Faça GET dos IDs exatos, conferindo parent, MIME, versão, capacidade de download, tamanho e checksums. Use `ares_archive_storage.resolve_media(logical_id, token=d.token)` para linhagens já catalogadas; para o arquivo nativo em análise, leia os bytes por `d.raw(file_id)` e valide tamanho, MD5 e SHA-256. Cruze IDs e hashes com o inventário. Um RAW na pasta de estoque não vira tratado; a ausência de match exato não prova ineditismo.
3. Com `ffprobe`, confira dimensão e duração; extraia frames em `ffmpeg` na abertura, em pontos internos e perto do fim e revise por arquivo. Compare produto mostrado, texto embutido e condições com a copy Meta e a evidência da oferta. Amplie o frame ou revise o trecho decisivo se houver dúvida. Evidência de upload não é evidência de oferta, proveniência ou elegibilidade.
4. Se produto ou agrupamento divergir, não associe um nome numérico a um sufixo canônico nem substitua a copy por conta própria. Registre por ID o lote encontrado e o que os frames demonstram, mantenha os arquivos onde estão e peça a decisão que falta. Se a mídia corrigida for compatível e o mapeamento inequívoco, não peça reconfirmação da pasta: avance pelo intake aplicável ou pela conciliação do tratado, mantendo autorização, direitos e gates de campanha.

**Verificação:** nome numérico visível sem correspondência de ID/hash não deve resolver um criativo canônico; mídia com produto diferente da copy não deve chegar ao registro de produção, à reserva ou ao pre-stage, mesmo quando download, hashes e pasta conferem. Na retomada, confira que a decisão foi vinculada ao request original e só os arquivos aprovados seguiram.

## Transição para uso humano

Kelly, Geizian ou gestor podem usar o asset diretamente. Nesse caso, registrar:

```text
used_by = HUMAN
campaign_owner = <humano>
reservation_status = RESERVADO_PELO_GESTOR | UTILIZADO
ares_eligible = false
```

Se o original for utilizado, a versão tratada correspondente também fica inelegível, salvo decisão expressa de reteste.

## Limites e escalonamento

- Creative Ops pode criar/tratar/inventariar sem executar campaign write automaticamente.
- Campaign write carrega skill/guardrails de campanha e valida autoridade atual.
- Budget/billing/credencial seguem gates próprios.
- Conteúdo editorial pertence à Atena.
- Permissão/infra/incidente escala para Zeus.

## Hard gate de referência/backend

Se criação depender de referência externa ou provider específico:

1. validar referência/asset/backend real;
2. tentar rotas técnicas permitidas;
3. se bloqueado, parar e reportar evidência curta;
4. só usar fallback após autorização explícita;
5. nunca rotular output de um backend como se viesse de outro.

## Checklist

- [ ] Referência e provider essenciais validados.
- [ ] Asset final real validado visual e tecnicamente.
- [ ] Metadata `clean=true`.
- [ ] Original → tratado registrado.
- [ ] Drive readback confirmado.
- [ ] Reserva e `ares_eligible` definidos.
- [ ] Meta × Drive conciliado antes de seleção/write.
- [ ] Campaign write executado somente com skill e autoridade correspondentes.
- [ ] Estado final confirmado por readback.
