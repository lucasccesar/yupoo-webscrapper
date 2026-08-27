# Yupoo Jersey Catalog Scraper

Coleta o catálogo de uma loja Yupoo de camisas de futebol (organizado em álbuns de fotos) e armazena os dados de forma estruturada, para no futuro alimentar um site que exibe esse catálogo.

## Language

**Loja (Store)**:
A conta Yupoo de um vendedor específico cujo catálogo é coletado. Este projeto coleta uma única loja fixa; a URL dessa loja não é versionada — vive só em configuração local (`YUPOO_STORE_URL`), nunca no código-fonte ou em texto commitado.
_Avoid_: Vendedor, Fornecedor

**Álbum (Album)**:
Um item do catálogo da Loja — corresponde a uma camisa específica e contém uma ou mais Fotos. É a unidade fundamental de coleta.
_Avoid_: Produto, Item, Listagem

**Foto (Photo)**:
Uma imagem individual pertencente a um Álbum, referenciada pela sua URL — nunca baixada ou copiada para armazenamento próprio.
_Avoid_: Imagem, Arquivo

**Título Raw (Raw Title)**:
O texto do título do Álbum exatamente como o vendedor escreveu, sem nenhuma normalização. Sempre preservado, mesmo quando o Álbum é parseado com sucesso.
_Avoid_: Nome, Descrição

**Time (Team)**:
O nome canônico e normalizado da seleção ou clube retratado no Álbum, resolvido a partir do Título Raw via um Apelido conhecido.
_Avoid_: Clube, Seleção (usar Time para os dois)

**Apelido (Alias)**:
Uma grafia alternativa de um Time como pode aparecer em um Título Raw (ex.: "Brazil", "Brasil" são Apelidos do mesmo Time). Mantido em uma tabela que cresce conforme novas grafias aparecem nos títulos coletados.
_Avoid_: Sinônimo, Variação

**Divisão (Division)**:
A liga ou campeonato nacional ao qual um Time pertence (ex.: "Premier League", "Série A (BRA)"). Times de seleção usam o valor fixo `"Seleção"` em vez de uma liga — nunca ficam sem Divisão.
_Avoid_: Liga (usar Divisão), Campeonato

**Peça (Garment)**:
A peça de vestuário anunciada no Álbum — camisa, shorts, calça, corta-vento ou manga longa. Independente do Tipo e da Versão, que continuam se aplicando (uma manga longa pode ser jogador ou torcedor, por exemplo). Fallback é `"camisa"`, não Desconhecido — é a peça esmagadoramente mais comum na Loja, e a maioria dos títulos não a nomeia explicitamente.
_Avoid_: Tipo de produto, Categoria (usar Tipo pra home/away)

**Faixa Etária (Age Group)**:
Se o Álbum é infantil ou adulto. Independente de Tipo, Versão e Peça. Fallback é `"adulto"`, mesma lógica da Peça — a Loja raramente escreve "adult", só sinaliza quando é `"infantil"` (ex.: "Kids").
_Avoid_: Idade, Tamanho (Tamanho é uma dimensão física à parte, não capturada)

**Tipo (Kit Type)**:
A categoria do uniforme retratado no Álbum — home, away, third, goalkeeper, special (edição especial/comemorativa, ex.: "Centenary Edition"), etc. Campo aberto: novos valores são reconhecidos conforme aparecem, sem lista fixa travada. Fallback é `"special"`, não Desconhecido — mesma lógica de Peça/Versão/Faixa Etária.
_Avoid_: Categoria, Modelo

**Versão (Version)**:
O nível/linha do uniforme — jogador (player version) ou torcedor (fan version); concept é um terceiro valor à parte. Um Álbum retrô continua sendo jogador ou torcedor (retrô não é um valor de Versão — já fica implícito na Temporada, um ano antigo). Fallback é `"torcedor"`, não Desconhecido: só é classificado como `"jogador"` quando o Título Raw cita explicitamente uma palavra-chave de versão jogador ("player version", "players edition", "jogador", "player", "players"); na ausência delas, assume-se torcedor.
_Avoid_: Qualidade, Grade, Retrô (Retrô não é Versão — é implícito na Temporada)

**Temporada (Season)**:
O ano ou intervalo de anos ao qual o uniforme se refere, extraído do Título Raw.
_Avoid_: Ano, Ciclo

**Necessita Revisão (needs_review)**:
Marca um Álbum cujo Time não foi identificado a partir do Título Raw — o único campo sem um fallback confiante. Tipo, Versão, Peça e Faixa Etária sempre resolvem pra um valor plausível (special/torcedor/camisa/adulto) e nunca disparam Necessita Revisão sozinhos: seus fallbacks são presunções aceitas, não incerteza.
_Avoid_: Pendente, Inválido, Desconhecido (não existe mais um valor "desconhecido" nos campos — Time é encontrado ou não, não há meio-termo)

**Marca d'água (Watermark)**:
O Álbum mais recente já coletado em uma execução anterior. Uma nova coleta percorre a Loja do mais novo para o mais antigo e para assim que encontra a Marca d'água, presumindo que tudo além dela já foi coletado.
_Avoid_: Checkpoint, Cursor
