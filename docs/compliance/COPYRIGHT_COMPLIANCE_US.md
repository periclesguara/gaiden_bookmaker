# Gaiden — Copyright & Compliance Engine

**[Full English version — read the complete specification in English](COPYRIGHT_COMPLIANCE_US_EN.md)**

**RinoBooks | GCE-US-001 | Version 1.0 | 2026-12-03**  
**Status: formal implementation specification / Especificação para implementação.**  
This document establishes mandatory release requirements. It is not evidence that the software controls have already been deployed or tested.

## Executive summary for publishing partners (English)

Gaiden BookMaker is RinoBooks' existing editorial production platform. The publisher's future editorial policy prioritizes original works and editions based on independently verified public-domain sources. Translations, adaptations, illustrations, cover artwork and other assets must be cleared separately.

RinoBooks commits to enforcing a fail-closed copyright and territorial-rights review before any commercial release: missing evidence, unresolved rights or expired licenses must block distribution. For literary works subject to the historical US 95-year copyright term, the conservative screening date is January 1 of the original publication year plus 96. In 2026, 1930 is the screening cutoff; in 2027, it becomes 1931. A passing date is not proof of rights. Foreign works, restored copyrights, unpublished works, later editions, special cases and licensing require separate verification. For example, a 1949 work such as George Orwell's Nineteen Eighty-Four is blocked in the United States absent documented rights or another established legal basis; January 1, 2045 is the screening date if the historical 95-year regime applies.

The planned Django compliance service will verify all assets, territories, formats, channels and contractual permissions; deny worldwide distribution unless all necessary rights are established; record evidence, rule versions and reviewer decisions; invalidate approval when files or rights change; and enforce checks across UI, API, CLI and asynchronous workflows. Where no authorized platform integration exists, a territorial release manifest and verified manual platform settings are required. If the platform cannot exclude a prohibited territory, distribution through that channel must be blocked.

KDP-specific checks include accurate contributor attribution, publishing-rights declarations, public-domain differentiation, generated-AI disclosure and KDP Select eligibility/exclusivity. Copyright eligibility is separate from platform eligibility. The implementation must pass unit and integration tests and human review before being considered operational; disputed or uncertain titles will not be released pending sufficient proof of rights. The publisher commits to observing applicable KDP policies, including service integrity, independently of copyright checks.

The complete technical specification, acceptance criteria and official legal/platform references follow. Future revisions and implementation evidence will be tracked through Git history. The controls are proposed requirements, not an assertion of existing deployment or guaranteed compliance.

---

## 1. Objetivo e política editorial

Priorizar obras autorais e edições derivadas de fontes comprovadamente em domínio público. O sistema deve impedir a liberação comercial de uma edição para os Estados Unidos quando os direitos necessários não estiverem demonstrados. A proteção aplica-se ao conteúdo principal, à edição-fonte e a todos os componentes da edição final.

Princípio obrigatório: negar por padrão (fail closed). Data ausente, fonte sem comprovação, direito incerto ou licença vencida deve impedir o lançamento. O bloqueio é por território, canal, formato e edição; não impede a edição interna do manuscrito.

## 2. Regra americana de triagem

Para obras literárias publicadas sob o regime histórico de até 95 anos de proteção, a data calculada de ingresso no domínio público é 1º de janeiro do ano de publicação original + 96. A duração termina no último dia do ano civil (17 U.S.C. §§ 304–305). [1, 2]

| Publicação original | Data calculada (regime de 95 anos) | Triagem em 03/12/2026 |
|---|---|---|
| 1930 | 01/01/2026 | Candidata à validação |
| 1931 | 01/01/2027 | Bloquear sem outra base |
| 1935 | 01/01/2031 | Bloquear sem outra base |
| 1949 | 01/01/2045 | Bloquear sem outra base |

Em 2026, o corte anual é 1930; a partir de 01/01/2027, passa a ser 1931. O cálculo deve usar a data prevista de distribuição, mas a liberação efetiva não pode ocorrer antes da data legal. O corte é um filtro conservador, não uma prova de domínio público nem uma regra universal.

## 3. Exceções e escopo

Para obras estrangeiras, verificar publicação, país de origem, histórico de proteção e eventual restauração de direitos (URAA, § 104A). A morte do autor ou o domínio público em outro país, isoladamente, não autorizam distribuição nos EUA. Obras inéditas, de publicação incerta ou com regime especial devem seguir revisão humana. [1, 3]

## 4. Cadastro e motor de decisão

Cada obra e cada edição terão registros próprios. A data histórica não pode ser substituída pela data da adaptação, da tradução, da digitalização ou da edição RinoBooks/Lillybooks.

| Entidade proposta | Dados mínimos obrigatórios |
|---|---|
| Work / SourceEdition | Título, autor(es), primeira publicação e país, data de criação quando pertinente, óbito(s), regime jurídico, edição-fonte, URL e evidência documental, data de verificação. |
| Edition / RightsAsset | Versão e idioma; vínculo à obra-fonte; natureza autoral/derivada; texto, tradução, capa, imagens, notas e outros ativos; titular, origem, licença ou prova de domínio público. |
| TerritorialRight | País ISO (US, BR, GB...), base jurídica, licença/contrato, formatos, canais, validade, exclusividade, comprovação, revisor e decisão. |
| ReleaseRequest / Decision | Edição e hash dos arquivos, canal, formato, países solicitados, data planejada, versão das regras, resultado, motivos, evidências e data de aprovação. |

## 5. Classificação de direitos nos EUA

| Base | Tratamento |
|---|---|
| Obra autoral / licenciada | Autorizar somente com cadeia de titularidade ou licença válida para todos os direitos, territórios, canais e formatos pretendidos. |
| Publicação anterior a 1978 | Triagem de 95 anos quando aplicável. Se ainda dentro do prazo, bloquear por padrão; eventual perda de direitos por formalidades exige prova e revisão, inclusive URAA. |
| Criação a partir de 1978 | Regra geral: vida do autor + 70 anos (último sobrevivente se coautoria). Para autoria anônima/pseudônima ou work made for hire, em regra, menor prazo entre publicação + 95 e criação + 120; revisar exceções. [1, 2] |
| Criada antes de 1978, inédita e sem copyright anterior | Aplicar § 303: regras do § 302, piso até 31/12/2002 e, se publicada até essa data, proteção pelo menos até 31/12/2047. Revisão obrigatória. |
| Data / regime desconhecido | Bloquear e solicitar evidências. Não presumir direitos por ausência de registro, pelo idioma ou pela disponibilidade na internet. |

## 6. Enforcement: bloqueio real de lançamento

O motor deve ser um serviço Django central, reutilizado pelo Writer, PrintBook e adaptadores de publicação. Ao informar o ano original, exibir a data calculada e o status US (aprovado, bloqueado ou revisão), com motivo e evidência necessária. A validação deve ocorrer no servidor, inclusive em API, CLI e tarefas assíncronas.

### Fluxo obrigatório

- Intake: cadastrar obra, fonte e componentes; ausência de dados gera revisão pendente.
- Rights Engine: avaliar cada componente em cada território, conforme legislação e contratos versionados; verificar evidências e validade.
- Channel Gate: validar restrições de distribuição do canal e de programas como KDP Select. Bloquear direitos mundiais se algum território estiver indeterminado ou proibido.
- Release Gate: impedir geração do pacote comercial ou liberação de publicação se o resultado for BLOCKED ou REVIEW. Permitir apenas arquivo interno identificado como não autorizado para distribuição.
- Revalidar imediatamente antes do lançamento e após alteração de data, arquivos, contrato, território, formato ou regras; invalidar aprovações antigas.

### Pseudocódigo normativo (triagem e liberação)

```python
def gate(edition, territory, channel, format, release_at):
    rules = current_verified_rules(territory, release_at)
    if not rules or not edition.has_required_evidence():
        return REVIEW("MISSING_EVIDENCE")
    for asset in edition.required_assets:
        if not valid_rights(asset, territory, channel, format, release_at):
            return BLOCKED("RIGHTS_NOT_CLEARED")
    if not channel_constraints_pass(edition, territory, channel):
        return BLOCKED("CHANNEL_RESTRICTION")
    return APPROVED  # approval bound to files, rights and rules

def historical_pd_candidate(year, as_of):
    return date(year + 96, 1, 1) <= as_of
    # only for verified applicable historical 95-year regime
```

### Integração com o KDP

Gerar manifesto de territórios permitidos e bloqueados; exigir seleção manual conferida no painel KDP e evidência do ajuste, se não houver integração autorizada. Para eBook, usar territórios individuais quando não houver direitos mundiais. Para impresso, respeitar os agrupamentos de países da plataforma. Se o canal não permitir excluir os territórios vedados, bloquear o canal inteiro. O Gaiden não controla a disponibilidade externa sem integração comprovada. [4]

## 7. Regras editoriais e testes de aceitação

Separar legalidade da publicação e elegibilidade comercial. No KDP, para clássicos com versão gratuita disponível, comprovar tradução original, anotações originais ou pelo menos dez ilustrações originais pertinentes. Modernização ou formatação isoladas não garantem diferenciação. Não habilitar KDP Select para conteúdo principal em domínio público; exigir direitos exclusivos e exclusividade conforme a política. [5, 6]

Registrar IA gerada versus assistida (texto, tradução, capa e imagens); exigir declaração ao KDP quando gerada. Direitos sobre material humano original não se estendem à fonte em domínio público nem automaticamente a conteúdo gerado por IA. [3, 5, 7, 8]

| Cenário de teste | Resultado exigido |
|---|---|
| 1930, regime histórico e fonte comprovados; todos os ativos autorizados; demais controles válidos | US: APPROVED em 01/01/2026 ou depois. |
| 1931, mesmos requisitos, sem licença ou exceção | US: BLOCKED em 31/12/2026; reavaliar em 01/01/2027. |
| 1984, George Orwell, 1949, sem licença dos EUA | US: BLOCKED; data conservadora de triagem: 01/01/2045, se aplicável o regime de 95 anos. |
| Obra de 1890; tradução de terceiro de 2020 sem permissão | US: BLOCKED; fonte antiga não libera a tradução. |
| Original de 2026 com titularidade comprovada e ativos autorizados | US: APPROVED; regra de 95 anos não bloqueia autoria própria. |
| Ano ausente, contrato expirado ou canal sem exclusão dos EUA | REVIEW ou BLOCKED; lançamento comercial vedado. |
| Direitos US aprovados; território adicional não verificado | Worldwide: BLOCKED. Apenas destinos expressamente liberados. |
| Alterar arquivo ou política após aprovação; tentar por API/CLI | Aprovação invalidada; exigir revalidação no servidor. |

### Critério de implantação

Criar app de compliance, migrações, serviços, testes unitários e de integração; corrigir declarações automáticas de domínio público nos templates. Preservar o Golden Master técnico e não considerar EPUBCheck uma validação jurídica. Aceite exige testes verdes, revisão de regras, evidências auditáveis, revisão humana de exceções e verificação de todos os pontos de exportação. Não publicar alterações sem revisão e teste de regressão.

## 8. Evidências e referências normativas

Entregáveis para revisão e eventual encaminhamento ao KDP: política de direitos, matriz territorial por título, relatório de testes, identificador do commit e links permanentes para o código relevante, documentação das regras e amostra de decisão de bloqueio. Remover informações pessoais, contratos confidenciais e segredos antes de compartilhar.

Acompanhar alterações legais e contratuais, registrar data de vigência e versão das regras, testar atualizações antes de ativá-las e impedir liberação quando a revisão normativa estiver vencida. O motor auxilia a análise documental; não substitui avaliação jurídica de casos excepcionais.

1. [U.S. Copyright Office — Duration FAQ](https://www.copyright.gov/help/faq/faq-duration.html)
2. [17 U.S.C., Chapter 3 — §§ 302–305](https://www.copyright.gov/title17/92chap3.html)
3. [17 U.S.C. § 104A — copyright restoration; § 103 — derivative works](https://www.copyright.gov/title17/92chap1.html)
4. Amazon KDP — [eBook distribution rights](https://kdp.amazon.com/pt_BR/help/topic/G200652410) e [print distribution rights](https://kdp.amazon.com/pt_BR/help/topic/G201834280)
5. [Amazon KDP — Publishing Public Domain Content](https://kdp.amazon.com/en_US/help/topic/G200743940)
6. [Amazon KDP — Cadastro no KDP Select](https://kdp.amazon.com/pt_BR/help/topic/GD9PMU58BV24QFZ7)
7. [Amazon KDP — Content Guidelines](https://kdp.amazon.com/en_US/help/topic/G200672390)
8. [U.S. Copyright Office — AI Report, Part 2 (2025-01-29)](https://copyright.gov/newsnet/2025/1060.html)

### Pontos de integração no repositório

Referências observadas na branch main: `web/pipeline/models.py`, `web/editorial/models.py`, `web/pipeline/templates/pipeline/copyright_en.md.j2` e templates equivalentes em outros idiomas. Localizar e mapear todas as rotas de exportação antes de modificar.

Fontes consultadas em 03/12/2026. Status: especificação de implementação; não representa certificação ou comprovação de controles já implantados.

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-03 | Initial US compliance specification and English executive summary; implementation and acceptance tests pending. |

Changes to this policy and implementation evidence must be versioned. No new commercial release may be approved under this policy without verified rights and the required review controls.
