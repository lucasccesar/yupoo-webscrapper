# Scraper em Python, storage em PostgreSQL, independente do backend Java

O backend futuro do site será em Java, mas a escolha de stack do scraper foi deixada em aberto ("use o que for melhor e mais rápido"). Decidimos Python para o scraper — iteração mais rápida em scraping/parsing de HTML e regras de título — e PostgreSQL como storage, consumível por qualquer stack (incluindo o Java futuro, via JDBC). Acoplar o scraper ao Java não trazia benefício, já que a única interface entre os dois processos é o banco de dados, não código compartilhado.
