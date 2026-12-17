# Produzir uma edição com manuscrito pronto

1. Importe a fonte pelo Intake como de costume e abra a edição no idioma
   desejado. Edições TXT/Markdown já cadastradas podem usar a mesma opção.
2. Na página de produção, clique em **Confirmar manuscrito pronto**. A
   confirmação aplica-se somente ao idioma da edição aberta e preserva os
   bytes importados. Normalize, Headings Cleaner, split, contrato do Drive,
   tradução e aprovação separada do Markdown são dispensados nesse fluxo.
3. Preencha o frontispício, o copyright e Sobre esta edição no editor de front
   matter. Use os créditos da edição. O botão de confirmação registra uma
   decisão editorial sobre o texto, sem criar contratos de tradução ou de
   direitos.
4. Adicione a capa. Se houver figuras internas, use os números de capítulo no
   nome dos arquivos, como `01.jpg` e `02.jpg`. Revise e aprove a prévia para
   habilitar as exportações. Mudanças editoriais pedem nova aprovação.
5. Gere o EPUB validado pelo EPUBCheck ou o PDF de leitura. O PDF usa a capa,
   as páginas iniciais e as figuras da prévia. Requer Pandoc e LuaLaTeX e pode
   ser baixado na página de produção. Para arquivos industriais de impressão,
   use os perfis de saída do PrintBook.

A confirmação aceita arquivos UTF-8 com extensão TXT, MD ou MARKDOWN. O
manuscrito fica em `BOOK.MD_FINAL`, acompanhado do registro de origem e
SHA-256 em `intake-ready-manuscript.json`, no diretório de build da edição.
Se já houver um miolo de conteúdo diferente, a operação para e preserva o
arquivo existente. Uma confirmação interrompida pode ser repetida com a mesma
fonte. Preserve ambos os arquivos de produção ao reverter a mudança de código.

## Diagramação do PDF

O botão Gerar PDF usa o pacote da prévia aprovada, com diagramação própria
para Pandoc/LuaLaTeX. O CSS do EPUB não controla o PDF. A capa ocupa a
primeira página inteira, com recorte central mínimo quando sua proporção
difere do formato 6 × 9 polegadas. As páginas iniciais são separadas; títulos
dos documentos HTML não são usados como uma folha de rosto automática.

As aberturas ilustradas têm página própria, com título e imagem centralizados;
o texto começa na página seguinte. Cada seção começa na próxima página disponível,
par ou ímpar, sem inserir versos vazios. O perfil usa fonte de 11 pontos,
margens espelhadas e imagens proporcionais sem flutuação ou legendas automáticas.
Fim fica sozinho na última página. Esse padrão segue a edição gratuita RinoBooks
usada como referência, sem fixar uma contagem de páginas para outros livros.

Quando o copyright aprovado identifica explicitamente RinoBooks e “Edição digital
gratuita”, o PDF inclui marca-d’água clara e rodapé de distribuição gratuita.
Outras edições não recebem esses avisos. A capa não recebe rodapé nem marca-d’água.
Os textos cadastrados, incluindo eventuais indicações de teste, são preservados;
a diagramação não altera o front matter aprovado nem o manuscrito.
