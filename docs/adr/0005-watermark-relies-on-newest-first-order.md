# Re-coleta incremental depende da listagem ser sempre mais-recente-primeiro

A Loja não expõe data de criação do Álbum na listagem nem oferece um seletor de ordenação visível na UI. Investigação técnica confirmou empiricamente — mas isso não é documentado ou garantido pela Yupoo — que a listagem vem ordenada por Álbum mais recente primeiro (id crescente com o tempo). Decidimos usar essa ordem como Marca d'água: a re-coleta manual percorre a listagem do início e para no primeiro Álbum já conhecido, sem varrer todas as páginas de novo.

**Consequences:** se a Yupoo mudar o comportamento padrão de ordenação da listagem sem aviso (ex.: adicionar um seletor de ordenação com outro padrão), a re-coleta passa a parar cedo demais e Álbuns novos são perdidos silenciosamente, sem erro visível. Vale revisitar essa suposição periodicamente ou monitorar contagem total de álbuns como sinal de alerta.
