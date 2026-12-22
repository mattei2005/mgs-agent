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
3. Com `ffprobe`, confira dimensão e duração; extraia frames com `ffmpeg` na abertura, em pontos internos e perto do fim. Compare produto, texto embutido e condições com a copy Meta e a evidência da oferta. Upload confirmado não comprova oferta, proveniência nem elegibilidade. Se a exportação parecer longa demais ou perder imagem/áudio depois de uma abertura válida, varra a duração completa e revise frames nativos antes, dentro e depois do intervalo detectado. Use os filtros abaixo como triagem, não como limiares de reprovação: fade, silêncio intencional ou fundo escuro com texto não são por si defeito. Uma abertura útil seguida de cauda inválida é problema do corte/exportação, não arquivo totalmente em branco. Quando tamanho e hashes do download conferem com o Drive, relate o que os bytes reproduzem sem atribuir a causa ao download, ao editor ou ao gestor.

   ```bash
   ffmpeg -hide_banner -nostdin -i "$VIDEO" \
     -vf 'scale=216:-2,blackdetect=d=2:pix_th=0.12:pic_th=0.84,freezedetect=n=-52dB:d=4' \
     -af 'silencedetect=noise=-48dB:d=3' -f null -
   ```

   Leia os intervalos em stderr; se o arquivo não tiver faixa de áudio, omita `-af`. Não corte nem substitua um original sem autorização.

4. Se produto ou agrupamento divergir, não associe um nome numérico a um sufixo canônico nem substitua a copy por conta própria. Registre por ID o lote encontrado e o que os frames demonstram, mantenha os arquivos onde estão e peça a decisão que falta. Ao explicar um defeito, forneça nome, timestamp ou intervalo e efeito visível/audível; se faltar comprovação do item no destino, trate a oferta como pendência separada, não como problema do MP4.
5. Quando o gestor indicar uma correção, liste novamente as pastas exatas autorizadas, com todos os resultados, antes de reler IDs antigos. Compare a cobertura por nome literal e parent, e `id`, `version`, `size` e `sha256Checksum` contra o snapshot. Um novo ID pode substituir o arquivo de mesmo nome; um novo ID ou versão com SHA-256 igual não corrige o conteúdo. Reutilize o QA quando os bytes forem iguais; se os bytes mudaram, baixe o novo ID, confira tamanho, MD5 e SHA-256 e refaça o QA apenas daquele membro. Repita no arquivo corrigido a checagem visual do defeito, inclusive perto do fim. Se o quadro amostrado trouxer uma página de oferta pequena, extraia o frame nativo (`ffmpeg -ss <tempo> -i <MP4> -frames:v 1 <quadro.png>`) e confira item, país/moeda e se é venda, acessório ou candidatura; a folha de contato sozinha pode tornar esses detalhes ilegíveis. Para nomes duplicados sem vínculo inequívoco, peça só os links dos membros ambíguos. Preserve grupos e parâmetros; avance pelo intake ou pela conciliação do tratado somente com os gates de mídia e oferta atendidos.

**Verificação:** nome numérico sem correspondência de ID/hash não resolve um criativo canônico; upload com bytes idênticos não corrige um defeito confirmado; confira visualmente a cauda detectada e não reprove silêncio intencional só por causa do filtro. Mídia com defeito material ou produto diferente da copy não chega ao registro de produção, à reserva ou ao pre-stage. Na retomada, confira que a decisão foi vinculada ao request original e só os arquivos aprovados seguiram.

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
