# Parsing de título determinístico (regras), não via LLM

Os títulos de Álbum não seguem um formato padronizado entre vendedores. Decidimos extrair Time, Tipo, Versão e Temporada com regras (dicionários de palavras-chave + tabela de Apelidos), sempre preservando o Título Raw e marcando Necessita Revisão quando a confiança é baixa — em vez de usar um LLM para interpretar o título.

**Considered Options:** parsing via LLM foi cogitado, mas descartado por não-determinismo (dificulta testar e reproduzir) e custo recorrente a cada re-scrape. As regras são determinísticas, testáveis e sem custo de execução; a tabela de Apelidos e os campos abertos de Tipo/Versão absorvem a cauda longa de nomenclatura sem exigir reprocessamento probabilístico.
