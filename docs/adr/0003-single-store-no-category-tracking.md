# Escopo: uma Loja fixa, sem rastreio de categoria/coleção

A Loja Yupoo organiza Álbuns em categorias e coleções hierárquicas e sobrepostas — um Álbum pode pertencer a mais de uma ao mesmo tempo. Decidimos manter o scraper restrito a uma única Loja (identificada só por configuração local, nunca hardcoded ou versionada — ver ADR 0006) e não rastrear categoria/coleção nenhuma; o Time extraído do Título Raw é a única informação de agrupamento capturada.

Generalizar para múltiplas lojas e modelar a relação N:N de categoria adicionaria complexidade real (a categoria da Yupoo é uma organização própria da loja, nem sempre útil pro site futuro) sem necessidade confirmada hoje. Ambos podem ser adicionados depois sem re-arquitetar o que já existe.
