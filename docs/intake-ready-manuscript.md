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

O PDF de leitura só fica disponível quando `intake-reading-pdf.json` vincula
seu SHA-256 à edição e à impressão digital da prévia aprovada atual. Alterar
o miolo, o front matter, a capa ou as figuras exige aprovar a prévia e gerar
novamente o PDF. PDFs anteriores sem esse registro também precisam ser
gerados novamente; o arquivo antigo é preservado até a nova geração concluir.
Uma falha de geração mantém o PDF anterior e seu registro. Preserve os dois
arquivos ao reverter o código. Nenhuma migração de banco é necessária.
