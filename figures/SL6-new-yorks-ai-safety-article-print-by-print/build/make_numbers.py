#!/usr/bin/env python3
"""make_numbers.py: NUMBERS_SIDE_BY_SIDE.tsv. Each quoted passage is found again, letters and digits only, in the print's numbered
lines; its page and lines come from that search. A passage not found stops the script.
Usage: python3 -I -B scripts/make_numbers.py --run <run folder> --out <folder>"""
import argparse, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
H = os.path.dirname(os.path.abspath(__file__))


def load():
    src = open(os.path.join(H, 'make_tables.py'), encoding='utf-8').read()
    src = src[:src.rfind('\nmain()')]
    g = {'__name__': 'mt', '__file__': os.path.join(H, 'make_tables.py')}
    exec(compile(src, 'make_tables.py', 'exec'), g)
    return g


NOT = 'not in this print'
# topic, section_2025, passage_2025 (or None), section_2026, passage_2026 (or None), search note for an absence
ROWS = [
    ('who is covered: the covered party, by name', '§ 1420.9', '"Large developer" means a person that has trained at least one frontier model and has spent over one hundred million dollars in compute costs in aggregate in training frontier models.',
     '§ 1420.10', '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars in the preceding calendar year.', ''),
    ('who is covered: a revenue line', '', None, '§ 1420.10', 'annual gross revenues in excess of five hundred million dollars in the preceding calendar year',
     'S6953-B: "gross revenues" 0 hits, "five hundred million dollars" 0 hits; the same search finds both in S8828 (SEARCHES.tsv)'),
    ('who is covered: a cost line on compute', '§ 1420.4 and § 1420.6(a)', 'the compute cost of which exceeds one hundred million dollars',
     '', None, 'S8828: "compute cost" 0 hits, "one hundred million dollars" 0 hits; the same search finds them in S6953-B 4 and 2 times (SEARCHES.tsv)'),
    ('who is covered: a cost line for distilled models', '§ 1420.6(b)', 'provided that the compute cost for such model produced by applying knowledge distillation exceeds five million dollars',
     '', None, 'S8828: "knowledge distillation" 0 hits, "five million dollars" 0 hits; S6953-B 3 and 1 (SEARCHES.tsv)'),
    ('who is covered: the compute line', '§ 1420.6(a)', 'an artificial intelligence model trained using greater than 10º26 computational operations (e.g., integer or floating-point operations)',
     '§ 1420.9(a)', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 10º26 integer or floating-point operations.', 'both prints set the figure as "10º26" in the text layer (read as printed at 150 dpi)'),
    ('the harm line', '§ 1420.7', '"Critical harm" means the death or serious injury of one hundred or more people or at least one billion dollars of damages to rights in money or property',
     '§ 1420.3(a)', 'will materially contribute to the death of, or serious injury to, more than fifty people or more than one billion dollars in damage to, or loss of, property arising from a single incident', ''),
    ('civil penalties (attorney general)', '§ 1422.1(a)', 'a civil penalty in an amount not exceeding ten million dollars for a first violation and in an amount not exceeding thirty million dollars for any subsequent violation.',
     '§ 1427.1', 'to recover a civil penalty in an amount not to exceed one million dollars for a first violation and in an amount not to exceed three million dollars per subsequent violation', ''),
    ('other relief', '§ 1422.1(b)', 'For a violation of section fourteen hundred twenty-one of this article, injunctive or declaratory relief.',
     '', None, 'S8828: "injunctive" 0 hits, "declaratory" 0 hits; S6953-B 1 and 1 (SEARCHES.tsv). The measure classes this 2025 sentence "mostly the same words" (53.3%) on the shared run "of section fourteen hundred twenty-one of this article".'),
    ('civil penalties (the office, per day)', '', None, '§ 1428.5(a)', 'a civil penalty of one thousand dollars for each day the entity fails to file a disclosure as required by this section or fails to correct false information',
     'S6953-B: "one thousand dollars" 0 hits (SEARCHES.tsv)'),
    ('hours to report an incident', '§ 1421.4', 'A large developer shall disclose each safety incident affecting the frontier model to the attorney general and division of homeland security and emergency services within seventy-two hours of the large developer learning of the safety incident',
     '§ 1422.3(a)', 'a frontier developer shall report any critical safety incident pertaining to one or more of its frontier models to the office within seventy-two hours from a determination that a critical safety incident has occurred', ''),
    ('hours to report an incident: imminent risk', '', None, '§ 1422.3(b)', 'If a frontier developer discovers that a critical safety incident poses an imminent risk of death or serious physical injury, the frontier developer shall disclose that incident within twenty-four hours to an authority',
     'S6953-B: "twenty-four hours" 0 hits (SEARCHES.tsv)'),
    ('days to publish a modified document', '§ 1421.3', 'If any material modifications are made, the large developer shall publish the safety and security protocol in the same manner as required pursuant to paragraph (c) of subdivision one of this section.',
     '§ 1421.2(b)', 'shall clearly and conspicuously publish the modified frontier AI framework and a justification for that modification within thirty days.', 'S6953-B: "thirty days" 0 hits; the 2025 sentence names no number of days'),
    ('review of the document', '§ 1421.3', 'A large developer shall conduct an annual review of any safety and security protocol required by this section',
     '§ 1421.2(a)', 'A large frontier developer shall review and, as appropriate, update its frontier AI framework at least once per year.', ''),
    ('how long records are kept', '§ 1421.1(b) and (d)', 'shall be retained for as long as a frontier model is deployed plus five years',
     '§ 1421.5(b)', 'shall retain the unredacted information for five years.', ''),
    ('internal-use summaries to the State', '', None, '§ 1422.2(a)', 'A large frontier developer shall transmit to the office a summary of any assessment of catastrophic risk resulting from internal use of its frontier models every three months',
     'S6953-B: "every three months" 0 hits, "internal use" 0 hits (SEARCHES.tsv lists the first)'),
    ('who enforces: civil action', '§ 1422.1', 'The attorney general may bring a civil action for a violation of this article',
     '§ 1427.1', 'The attorney general may bring a civil action to recover a civil penalty', ''),
    ('who receives the document and incident reports', '§ 1421.1(c)(i)', 'transmit a copy of such redacted safety and security protocol to the attorney general and division of homeland security and emergency services',
     '§ 1420.16', '"Office" means an office within the department of financial services, which shall report to the superintendent of financial services and is tasked with implementation of this article.',
     'S8828: "division of homeland security and emergency services" 0 hits; S6953-B: "department of financial services" 0 hits (SEARCHES.tsv)'),
    ('who may levy penalties besides the attorney general', '', None, '§ 1428.5', 'the office may, after notice and hearing, levy civil penalties, fees, and costs as follows:',
     'S6953-B names no office; "superintendent" 0 hits (SEARCHES.tsv)'),
    ('a bar on deploying a model', '§ 1421.2', 'A large developer shall not deploy a frontier model if doing so would create an unreasonable risk of critical harm.',
     '', None, 'S8828: "shall not deploy" 0 hits, "unreasonable risk" 0 hits; S6953-B 1 and 3 (SEARCHES.tsv)'),
    ('a bar tied to a filing (not a risk test)', '', None, '§ 1428.1', 'no large frontier developer may develop, deploy, or operate a frontier model, in whole or in part in New York state, without having a current disclosure statement filed with the office and paying the required share.',
     'S6953-B: "disclosure statement" 0 hits (SEARCHES.tsv)'),
    ('any audit', '', None, '', None,
     '"audit" and "auditor": 0 hits in either print. Control: the same search finds "injunctive" (S6953-B) and "superintendent" (S8828); a planted term finds nothing. Third parties as printed: S6953-B § 1421.1(d) test records "that provides sufficient detail for third parties to replicate the testing procedure" (p4 l26-31); S8828 § 1421.1(e) "using third parties to assess the potential for catastrophic risks" (p4 l30-31) and § 1421.3(b)(iii) "the extent to which third-party evaluators were involved" (p5 l16).'),
    ('the document a developer must write: its printed name', '§ 1420.12', '"Safety and security protocol" means documented technical and organizational protocols that:',
     '§ 1420.7', '"Frontier AI framework" means documented technical and organizational protocols to manage, assess, and mitigate catastrophic risks.',
     '"safety and security protocol": S6953-B 12 hits, S8828 0; "frontier AI framework": S6953-B 0, S8828 13 (SEARCHES.tsv)'),
    ('the document before each deployment', '§ 1421.1', 'Before deploying a frontier model, the large developer of such frontier model shall do all of the following:',
     '§ 1421.3(a)', 'a frontier developer shall clearly and conspicuously publish on its internet website a transparency report containing all of the following:', '"transparency report": S6953-B 0, S8828 2 (SEARCHES.tsv)'),
    ('the filing with the State', '', None, '§ 1428.2', 'It shall be renewed every two years, whenever ownership of the frontier model is transferred or whenever there is a material change to the information reported in the previously filed disclosure statement, whichever occurs earlier.',
     'S6953-B: "disclosure statement" 0 hits, "every two years" 0 hits (SEARCHES.tsv)'),
    ('owners to be listed in the filing', '', None, '§ 1428.3(c)', 'a list of all persons or entities that beneficially own a five percent or greater interest in such large frontier developer at the time of the filing of the disclosure statement',
     'S6953-B: no filing (above)'),
    ('fees', '', None, '§ 1428.4', 'Large frontier developers shall be assessed in pro rata shares by the department to defray the operating expenses, including all direct and indirect costs, of administering the obligations imposed by this article.',
     'S6953-B: "assessed in pro rata" not found (searched as a passage)'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    g = load()
    root = os.path.join(a.run, 'overlap_root', 'texts')
    st25 = g['stream'](os.path.join(root, 's6953b_layout.txt'), r'6953--B')
    st26 = g['stream'](os.path.join(root, 's8828_layout.txt'), r'8828')

    def where(st, t):
        s, pos = st
        k = g['lo'](t)
        i = s.find(k)
        if i < 0:
            raise SystemExit('NOT FOUND: ' + t[:80])
        p0, p1 = pos[i], pos[i + len(k) - 1]
        return 'p%d l%d-%d' % (p0[0], p0[1], p1[1]) if p0[0] == p1[0] else 'p%d l%d to p%d l%d' % (p0[0], p0[1], p1[0], p1[1])

    assert g['lo']('assessed in pro rata') not in st25[0]
    with open(os.path.join(a.out, 'NUMBERS_SIDE_BY_SIDE.tsv'), 'w', encoding='utf-8') as f:
        f.write('topic\tS6953-B_2025_section\tS6953-B_page_lines\tS6953-B_as_printed\tS8828_2026_section\tS8828_page_lines\tS8828_as_printed\tsearch_and_control_for_an_absence\n')
        for topic, s25, t25, s26, t26, note in ROWS:
            c25 = (where(st25, t25), t25) if t25 else ('', NOT)
            c26 = (where(st26, t26), t26) if t26 else ('', NOT)
            f.write('\t'.join((topic, s25, c25[0], c25[1], s26, c26[0], c26[1], note)) + '\n')
    print('numbers written')


main()
