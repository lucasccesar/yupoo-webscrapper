# Fotos referenciadas por URL, nunca baixadas

Cada Álbum tem várias Fotos hospedadas no CDN da Yupoo (`photo.yupoo.com`). Investigação técnica confirmou que essas URLs são determinísticas e não carregam token ou timestamp de expiração. Decidimos armazenar apenas a URL de cada Foto, sem baixar/copiar os arquivos.

**Consequences:** o catálogo passa a depender da Yupoo manter essas imagens no ar. Se a loja ou um álbum específico for removido do lado da Yupoo, a Foto correspondente fica órfã, sem fallback local — essa suposição vale revisitar se a confiabilidade da loja de origem virar um problema.
