# Enumeração de álbuns via `/albums/?tab=gallery`, não a listagem padrão

A listagem padrão da Loja (`/albums/`, layout `category_commerce`) mostra os álbuns agrupados em coleções em destaque — 25 páginas, ~84 álbuns únicos por página no momento da investigação. A aba `tab=gallery` (layout `album`, uma grade simples sem agrupamento) mostra bem mais conteúdo — 52 páginas, ~120 álbuns únicos por página. Tudo indica que a listagem padrão é um subconjunto curado (só o que foi organizado em coleções), enquanto `tab=gallery` é o catálogo bruto completo.

Decidimos trocar a fonte de enumeração de álbuns pra `tab=gallery`, já que o objetivo do projeto é capturar o catálogo inteiro da loja, não só a vitrine em destaque. Confirmamos que `tab=gallery` também vem newest-first (mesma suposição da ADR 0005 continua válida), e o markup do card muda (`album__main` em vez de `album3__main`, mas o mesmo padrão de atributo `title`) — `scraper/listing.py` reconhece os dois formatos.

**Consequences:** o volume de álbuns e o tempo de primeira coleta completa mais que dobram frente à estimativa original baseada na listagem padrão.
