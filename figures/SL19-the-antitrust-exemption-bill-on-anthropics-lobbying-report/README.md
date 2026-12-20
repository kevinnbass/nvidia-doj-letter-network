# The antitrust bill on Anthropic's lobbying report

1. On July 23, 2026, Sen. Adam Schiff introduced S. 5105 with original cosponsor Sen. Jim Banks. The bill proposed a conditional antitrust defense for certain joint efforts to reduce defined AI security risks.
2. For both branches of §3(a), the bill defines exclusive purpose in §2(7). At most an insubstantial part of the action could serve other purposes. Section 3(a)(1) covers providing or exchanging information or assistance under specified conditions. Under §3(a)(2), at least two non-Federal entities would have to coordinate or agree on a delay or restriction to reduce covered risks. They would have to give the Justice Department's antitrust chief written details of the specific risk and scope before undertaking the delay or restriction. See [the proof rule and limits](LIMITS.md).
3. Anthropic's July–September 2026 lobbying report, posted Oct. 20, lists the bill in three issue areas. All three entries refer generally to AI provisions. They state no position on S. 5105.
4. In its Nov. 18, 2026 prospectus, pp. 101–102, Anthropic reported an earlier suggestion that public work on safety standards with the U.S. government and other frontier developers may warrant a narrow exemption or safe harbor. The standards included the pace of capability development. The passage gives no date for the suggestion.
5. On printed page 73 of the same prospectus, Anthropic said measures of the kind it advocates would apply to it if adopted and could affect how and when it develops or releases new models. Page 241 focuses on using AI to accelerate AI development. Anthropic said progress under government standards for the industry could be faster or slower depending on advances in safety, alignment and security. These passages concern possible standards. They do not identify the measures as S. 5105.

## The two cards

1. [Three documents in date order](card_1_the_antitrust_exemption_three_documents.png) shows the introduced Senate text, one complete entry from the lobbying report and the prospectus sentence across two printed pages. The labels identify cuts and the document formats.
2. [Selected dates and the prospectus count](card_2_antitrust_and_the_pace_of_ai_by_date.png) separates dated events from passages with uncertain placement. Each square represents one prospectus sentence containing the word antitrust, in reading order. Of 12 such sentences, the seventh describes the possible exemption. The count measures words in the filing. It says nothing about the weight of a position.

## How to read the tables

| File | What each row supplies |
| --- | --- |
| [Claims](claims.tsv) | Source location, exact search text, saved file and original hashes, address and result. C rows are sources. P rows are deliberately false test strings. |
| [Counts](counts.tsv) | Each value and the table or government file that supplies it. |
| [Display data](tables/card_2_selected_passages.tsv) | Each dated or separately placed item, source label, words displayed, quotation or paraphrase, and evidence references. |
| [Company and CEO passages](tables/anthropic_dated_sentences_on_antitrust_coordination_and_pace.tsv) | Date, speaker, work, address, page, original passage, subject, display treatment, file and hashes. |
| [Prospectus passages](tables/prospectus_sentences_antitrust_safe_harbor_pace.tsv) | Printed pages, inclusion flag, topic and complete sentence for each search hit. The flag selects the 12 marks. |
| [S. 5105 as introduced](tables/bill_s5105_every_provision_as_introduced.tsv) | Hierarchical provision, heading and text, including all risk thresholds. Read subclauses with their parent clauses. |
| [Bill history](tables/bill_s5105_status.tsv) | Date, sponsor, original cosponsor, both Senate actions, related House bill and time of the status update. |
| [Endorser list](tables/sponsors_release_endorsers_as_printed.tsv) | Names in order from the endorsement paragraph in Sen. Schiff's July 23 release. |
| [All saved Anthropic filings](tables/every_anthropic_federal_report_read.tsv) | ID, date, type, client, registrant, API page and separate matches by bill number or title. Includes registrations. |
| [The three entries](tables/the_report_lines_naming_s5105.tsv) | Issue, number of items, position, exact wording, reported contacts, timestamp, print address and hash. |
| [Items in those issue areas](tables/filing_items_by_issue.tsv) | Each printed item in field 16, in order, tagged if it names S. 5105. All come from one filing. |
| [Comparison groups](tables/mirror_client_groups.tsv) and [filings](tables/mirror_filings.tsv) | Client prefix, distinct IDs excluding registration forms, dates, separate number and title matches and controls. The filing table preserves each client name and the exact similar title. |
| [Alternative Google count](tables/mirror_scope_sensitivity.tsv) | Additional on-behalf-of rows and the expanded selection. The expanded row includes the main selection. |
| [Company search](record/company_bill_search.tsv) and [term counts](record/anthropic_documents_searched_for_antitrust_safe_harbor_carve_out_coordination_pace.tsv) | Indexed source or supplemental render, search results, checks and file hashes. |
| [Saved government pages](pages/INDEX.tsv), [other documents](record/company_documents_and_kept_outside.tsv), [API pages](record/disclosure_api_pages.tsv) and [overlapping IDs](record/repeated_filing_origins.tsv) | Source addresses, hashes, UTC retrieval times and matching IDs found on overlapping pages. The outside document list keeps printed dates separate from retrieval times. |

[Rebuild the cards](REPRODUCE.md) or [inspect the checks](CHECKS.md). The [layout](layout.tsv) records every label, crop and count mark with its measured bounds and color. [Limits](LIMITS.md) explains the different comparison populations and the distinction between the proposed defense and the prospectus.
