# Consolidar backups locais sem perder a recuperação

Pedido Rodolfo `344196393512075265`, mensagem `1578233919604793365`, thread `1577695660730486892`. Inventário/qualificação autorizados. Exclusão ampla, mudança recorrente ou alteração de autoridade não autorizadas por confirmação de um lote anterior. Proposta não é política ativa.

## Financeiro: o que pode passar pelo gate

- Bancos descartáveis e arquivos de restauração gerados por testes concluídos: preservar código, fixtures, recibos e dependências. Testes novos geram IDs novos, mas o estado exato de um teste antigo se perde ao apagar seu banco.
- Cópias locais de dumps, tar e JSON: só quando a cópia sobrevivente exata for íntegra, recuperável e livre de dependência no caminho original; backups de mudança, parciais GAM e arquivos de trilha não são descartáveis por nome.
- Fora do descarte: PostgreSQL de produção `mgs_finance` no MatteiInc01, exercícios históricos e fatos financeiros, trilha e fontes originais, backups necessários para rollback e recuperação, ativos do app, fixtures e consumidores atuais. O snapshot Hostinger `1767265` não captura MatteiInc01.
- Revisão inicial: 26 objetos com famílias explícitas de teste fora do conjunto previamente retido (19 bancos + 7 tar, 5,221 GiB; subconjunto, não adicional aos 36,95 GiB). Sem descritores abertos na observação; todos têm referências documentais. Três bancos (0,630 GiB) também têm bloqueio anterior comprovado por consumidor de verificação; manter. Ausência de referência de processo não demonstra independência. Nenhum novo objeto qualificado para execução nesta etapa. Os lotes fechados não serão repetidos.

## Recuperação externa antes de reduzir a local

- Hostinger `1767265`: provider API retornou ausência de snapshot e listou dois backups automáticos (mais recente 2026-12-03 02:01:43 UTC). O inventário não prova restauração. O MCP Zeus só permite GET. Não ampliar integração nem acessar rota paralela para contornar essa limitação.
- Fonte oficial `https://docs.hostinger.com/vps/snapshots-and-backups`: um snapshot pontual, expira em um dia, substitui a VM inteira quando restaurado. Usar imediatamente antes da janela de limpeza pelo hPanel existente; não usar como único backup nem restaurar produção para testar. Backup periódico do provedor permanece e não ocupa disco do guest. Nenhuma mudança de cobrança.
- O DR MGS completo externo já inclui dump PostgreSQL remoto, infraestrutura do Financeiro, arquivos MGS e três perfis. Não é uma imagem de todo o filesystem nem garante cada backup transacional histórico. Último completo PASS 02/12; a rotina de 03/12 falhou por falta de espaço de preparação (`4e7bbebc14436be93b366e26`) e a última restauração isolada PASS foi de 29/11, geração diferente. Proteção horária é adicional, não substitui o completo.
- A medição atual tem 33,72 GiB livres e a estimativa canônica do completo é 31,35 GiB com reserva; folga adicional 2,36 GiB. Não iniciar um segundo escritor, um tar geral no mesmo disco nem confundir nova proteção com replay do ponto histórico. A janela natural do produtor completo e a fila de continuidade mantêm a autoridade e o estado próprios. Validar headroom fresco, janela adequada, archive+ACK via SA e depois restauração isolada da geração exata. Não apagar a última recuperação local enquanto não houver substituto validado por classe.

## Decisão consolidada, não execução

Preparar um único catálogo aditivo de ativos locais, não somar pai e filho, mapear recuperação e consumidores por família, tratar referências de evidência separadamente de consumidores operacionais. Congelar um único manifesto com alvos locais exatos, contagens, bytes físicos, exclusivos a preservar, impacto irreversível e validação. Só então pedir confirmação crítica. Em paralelo, a proposta recorrente reduz o acúmulo na origem, usa backups existentes em vez de criar outro cron de cópia global e não altera roteamento, agenda ou retenção até prova e gate próprios. 'Um backup só de tudo' é um pacote completo fora da VPS, não manter um único ponto recuperável nem presumir que substitui rollback granular. Zero exclusões, zero snapshots criados, zero retentivas/schedules alterados neste turno.

Evidência: `data/backup-consolidation-preflight-1578233919604793365.json`, `data/finance-storage-audit-1578231331949912107.json`, consultas GET Hostinger, estado do DR e checkpoint vigente da ocorrência.
