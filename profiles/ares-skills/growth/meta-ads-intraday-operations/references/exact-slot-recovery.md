# Recuperação da ocorrência exata de Intraday

Congele a ocorrência pelo instante agendado do executor e pelo fuso da operação, não pela última saúde do job. Um tick sem relatório ou de outro horário não fecha a ocorrência: vincule o artefato e o recibo ao mesmo slot e verifique por GET todos os IDs, destino, autor e hashes. Releia o journal após os GETs para não fechar com estado que mudou em paralelo. Se o slot passou sem artefato, não rotule uma coleta cumulativa nova como o corte perdido.

Depois do fim de um corte cumulativo sem artefato, mantenha a ocorrência aberta para o verificador determinístico do supervisor, sem novas sessões de recuperação nem reexecução do produtor. Exclua somente a chave expirada do despacho e preserve o dono ativo, a cadência do produtor, o próximo slot independente e os bloqueios humanos. Isso evita consumir a fila com rodadas incapazes de reconstruir o mesmo corte.

Valide com casos de tick saudável sem entrega, execução de outro horário, parte ausente, autor ou conteúdo divergente, writer ativo, e entrega exata integral. Depois do prazo, teste ticks repetidos sem despacho da chave expirada, readback exato ainda capaz de fechar a ocorrência e avanço das outras chaves da fila. O caso positivo não deve chamar o produtor de novo.
