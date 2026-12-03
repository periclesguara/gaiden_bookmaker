# Gaiden — Copyright & Compliance Engine

**RinoBooks | GCE-US-001 | Version 1.0 | 2026-12-03**  
**Status: formal implementation specification.**  
This document establishes mandatory release requirements. It is not evidence that the software controls have already been deployed or tested.

[Portuguese version / Versão em português](COPYRIGHT_COMPLIANCE_US.md)

## Executive summary for publishing partners

Gaiden BookMaker is RinoBooks' existing editorial production platform. The publisher's future editorial policy prioritizes original works and editions based on independently verified public-domain sources. Translations, adaptations, illustrations, cover artwork and other assets must be cleared separately.

RinoBooks commits to enforcing a fail-closed copyright and territorial-rights review before any commercial release: missing evidence, unresolved rights or expired licenses must block distribution. For literary works subject to the historical US 95-year copyright term, the conservative screening date is January 1 of the original publication year plus 96. In 2026, 1930 is the screening cutoff; in 2027, it becomes 1931. A passing date is not proof of rights. Foreign works, restored copyrights, unpublished works, later editions, special cases and licensing require separate verification. For example, a 1949 work such as George Orwell's Nineteen Eighty-Four is blocked in the United States absent documented rights or another established legal basis; January 1, 2045 is the screening date if the historical 95-year regime applies.

The planned Django compliance service will verify all assets, territories, formats, channels and contractual permissions; deny worldwide distribution unless all necessary rights are established; record evidence, rule versions and reviewer decisions; invalidate approval when files or rights change; and enforce checks across UI, API, CLI and asynchronous workflows. Where no authorized platform integration exists, a territorial release manifest and verified manual platform settings are required. If the platform cannot exclude a prohibited territory, distribution through that channel must be blocked.

KDP-specific checks include accurate contributor attribution, publishing-rights declarations, public-domain differentiation, generated-AI disclosure and KDP Select eligibility/exclusivity. Copyright eligibility is separate from platform eligibility. The implementation must pass unit and integration tests and human review before being considered operational; disputed or uncertain titles will not be released pending sufficient proof of rights. The publisher commits to observing applicable KDP policies, including service integrity, independently of copyright checks.

The complete technical specification, acceptance criteria and official legal/platform references follow. Future revisions and implementation evidence will be tracked through Git history. The controls are proposed requirements, not an assertion of existing deployment or guaranteed compliance.

---

## 1. Objective and editorial policy

Prioritize original works and editions derived from verified public-domain sources. The system must prevent the commercial release of an edition in the United States when the necessary rights have not been established. The protection applies to the principal content, the source edition and all components of the final edition.

Mandatory principle: fail closed. A missing date, undocumented source, uncertain right or expired license must prevent release. The restriction applies by territory, channel, format and edition; it does not prevent internal manuscript editing.

## 2. US copyright screening rule

For literary works published under the historical copyright regime of up to 95 years, the calculated public-domain entry date is January 1 of the original publication year plus 96. The term expires on the last day of the calendar year (17 U.S.C. §§ 304–305). [1, 2]

| Original publication | Calculated date (95-year regime) | Screening as of December 3, 2026 |
|---|---|---|
| 1930 | 2026-01-01 | Candidate for verification |
| 1931 | 2027-01-01 | Block unless another legal basis is established |
| 1935 | 2031-01-01 | Block unless another legal basis is established |
| 1949 | 2045-01-01 | Block unless another legal basis is established |

In 2026, the annual cutoff is 1930; on January 1, 2027, it advances to 1931. The calculation must use the planned distribution date, but the actual release must not occur before the applicable legal date. The cutoff is a conservative filter, not proof of public-domain status or a universal rule.

## 3. Exceptions and scope

For foreign works, verify publication, country of origin, copyright history and any restoration of copyright (URAA, § 104A). The author's death or public-domain status in another country does not, by itself, authorize distribution in the United States. Unpublished works, works with uncertain publication histories and works subject to special regimes must undergo human review. [1, 3]

## 4. Records and decision engine

Each work and edition must have its own records. The historical publication date must not be replaced by the date of adaptation, translation, digitization or publication of the RinoBooks/Lillybooks edition.

| Proposed entity | Minimum required data |
|---|---|
| Work / SourceEdition | Title, author(s), first publication date and country, creation date where relevant, date(s) of death, legal regime, source edition, URL and documentary evidence, verification date. |
| Edition / RightsAsset | Version and language; relationship to source work; original or derivative status; text, translation, cover, illustrations, notes and other assets; rights holder, provenance, license or evidence of public-domain status. |
| TerritorialRight | ISO country code (US, BR, GB, etc.), legal basis, license/contract, formats, channels, validity period, exclusivity, supporting evidence, reviewer and decision. |
| ReleaseRequest / Decision | Edition and file hashes, channel, format, requested countries, planned date, rule version, outcome, reasons, evidence and approval date. |

## 5. US rights classification

| Legal basis | Required treatment |
|---|---|
| Original or licensed work | Approve only when ownership or a valid license is documented for all necessary rights, territories, channels and formats. |
| Publication before 1978 | Apply the 95-year screening rule where applicable. If the work is still within the term, block by default; any loss of rights through historical formalities requires proof and review, including URAA restoration. |
| Creation in or after 1978 | General rule: life of the author plus 70 years (last surviving author for joint works). For anonymous, pseudonymous or work-made-for-hire works, generally the shorter of publication plus 95 years or creation plus 120 years; review exceptions. [1, 2] |
| Created before 1978, unpublished and not previously copyrighted | Apply § 303: the rules of § 302, with a minimum term through December 31, 2002, and, if published by that date, protection at least through December 31, 2047. Mandatory review. |
| Unknown date or regime | Block and request evidence. Do not presume rights based on absence of registration, language or availability online. |

## 6. Enforcement: effective release blocking

The engine must be a central Django service reused by Writer, PrintBook and publishing adapters. When the original publication year is entered, display the calculated date and the US status (approved, blocked or review), with the reason and required evidence. Validation must occur server-side, including API, CLI and asynchronous tasks.

### Mandatory workflow

- Intake: register the work, source and components; missing data triggers pending review.
- Rights Engine: evaluate each component in each territory under versioned legislation and contractual rules; verify evidence and validity.
- Channel Gate: validate channel distribution restrictions and programs such as KDP Select. Block worldwide rights whenever any territory is prohibited or undetermined.
- Release Gate: prevent creation of a commercial release package or authorization to publish if the result is BLOCKED or REVIEW. Allow only an internal file clearly marked as not authorized for distribution.
- Revalidate immediately before release and whenever dates, files, contracts, territories, formats or rules change; invalidate outdated approvals.

### Normative pseudocode (screening and release)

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

### KDP integration

Generate a manifest of permitted and blocked territories. If no authorized integration is available, require verified manual territory selection in the KDP dashboard and evidence of the settings. For eBooks, use individual territories when worldwide rights are unavailable. For print, respect the platform's territory groupings. If the channel cannot exclude prohibited territories, block that channel entirely. Gaiden cannot control external availability without a verified integration. [4]

## 7. Editorial rules and acceptance tests

Separate legal publishing rights from commercial eligibility. For KDP classics for which a free version is available, substantiate an original translation, original annotations or at least ten relevant original illustrations. Modernization or formatting alone does not guarantee differentiation. Do not enable KDP Select for predominantly public-domain content; require exclusive rights and digital exclusivity in accordance with the applicable policy. [5, 6]

Record AI-generated versus AI-assisted content (text, translation, cover and images); require KDP disclosure when AI-generated content is present. Rights in original human-created material do not extend to the public-domain source or automatically to AI-generated content. [3, 5, 7, 8]

| Test scenario | Required outcome |
|---|---|
| 1930 work, verified historical regime and source; all assets cleared; all other controls satisfied | US: APPROVED on or after 2026-01-01. |
| 1931 work, same conditions, without a license or exception | US: BLOCKED on 2026-12-31; reassess on 2027-01-01. |
| Nineteen Eighty-Four, George Orwell, 1949, without US publishing rights | US: BLOCKED; conservative screening date 2045-01-01, if the 95-year regime applies. |
| Work from 1890; unauthorized third-party translation from 2020 | US: BLOCKED; an old source does not clear the translation. |
| Original 2026 work with documented ownership and cleared assets | US: APPROVED; the 95-year rule does not block the owner's original work. |
| Missing year, expired contract or channel unable to exclude the US | REVIEW or BLOCKED; commercial release prohibited. |
| US rights approved; an additional territory not verified | Worldwide: BLOCKED. Only expressly approved destinations may be selected. |
| File or policy changes after approval; attempted release via API/CLI | Approval invalidated; server-side revalidation required. |

### Deployment acceptance criteria

Create the compliance application, migrations, services, unit tests and integration tests; correct automatic public-domain statements in templates. Preserve the technical Golden Master and do not treat EPUBCheck as legal validation. Acceptance requires passing tests, rule review, auditable evidence, human review of exceptions and verification of every release/export entry point. Do not deploy changes without review and regression testing.

## 8. Evidence and normative references

Deliverables for review and potential submission to KDP: rights policy, per-title territorial matrix, test report, commit identifier and permanent links to relevant code, rule documentation and a sample blocking decision. Remove personal information, confidential contracts and secrets before sharing.

Monitor legal and contractual changes, record the effective date and version of rules, test updates before activation and prevent release when required regulatory review is overdue. The engine supports documentary review; it does not replace legal assessment of exceptional cases.

1. [U.S. Copyright Office — Duration FAQ](https://www.copyright.gov/help/faq/faq-duration.html)
2. [17 U.S.C., Chapter 3 — §§ 302–305](https://www.copyright.gov/title17/92chap3.html)
3. [17 U.S.C. § 104A — copyright restoration; § 103 — derivative works](https://www.copyright.gov/title17/92chap1.html)
4. Amazon KDP — [eBook distribution rights](https://kdp.amazon.com/en_US/help/topic/G200652410) and [print distribution rights](https://kdp.amazon.com/en_US/help/topic/G201834280)
5. [Amazon KDP — Publishing Public Domain Content](https://kdp.amazon.com/en_US/help/topic/G200743940)
6. [Amazon KDP — KDP Select enrollment](https://kdp.amazon.com/en_US/help/topic/GD9PMU58BV24QFZ7)
7. [Amazon KDP — Content Guidelines](https://kdp.amazon.com/en_US/help/topic/G200672390)
8. [U.S. Copyright Office — AI Report, Part 2 (2025-01-29)](https://copyright.gov/newsnet/2025/1060.html)

### Repository integration points

References observed on the main branch: `web/pipeline/models.py`, `web/editorial/models.py`, `web/pipeline/templates/pipeline/copyright_en.md.j2` and equivalent templates in other languages. Locate and map every export path before making modifications.

Sources consulted for the original specification on December 3, 2026. Status: implementation specification; not a certification or proof of deployed controls.

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-03 | Initial US compliance specification; complete English translation of the bilingual specification; implementation and acceptance tests pending. |

Changes to this policy and implementation evidence must be versioned. No new commercial release may be approved under this policy without verified rights and the required review controls.
