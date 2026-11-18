"""Six distinct reports over the canonical record; material caveats preserved in both modes."""
import argparse
import html
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'skills/client-workspace/scripts'))
from bga_runtime.record_schema import normalize_record, readiness

KINDS = {'assessment': 'Business Assessment', 'pricing': 'Pricing and Profitability Review',
         'local': 'Local Market Opportunity Review', 'meeting': 'Consulting Meeting Agenda',
         'plan': 'Business Action Plan', 'progress': 'Business Progress Review'}


def clean(value):
    if value is None or value == '' or value == [] or value == {}:
        return 'Unknown — needs confirmation'
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, allow_nan=False)
    value = html.escape(str(value)).replace('\r', ' ').replace('\n', ' ')
    for char in ('\\', '`', '*', '_', '[', ']', '#', '|'):
        value = value.replace(char, '\\' + char)
    return value


def table(headers, rows):
    if not rows:
        return ['No reviewed information supplied for this section.', '']
    return ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join('---' for _ in headers) + ' |'] + [
        '| ' + ' | '.join(clean(v) for v in row) + ' |' for row in rows] + ['']


def section(output, title):
    output.extend(['## ' + title, ''])


def considerations(output, record):
    section(output, 'Evidence, assumptions and limitations')
    evidence = record['evidence']
    output.extend(table(['Finding', 'Status', 'Source', 'Date/period'], [
        (x.get('finding'), x.get('status'), x.get('source', x.get('source_refs')), x.get('date', x.get('period'))) for x in evidence]))
    for assumption in record['assumptions']:
        output.append('- **Assumption:** ' + clean(assumption.get('assumption', assumption.get('text', assumption))))
    if not evidence:
        output.append('Evidence not yet supplied; conclusions remain provisional or insufficient for the decision.')
    for calculation in record['calculations']:
        result = calculation.get('output', {})
        if isinstance(result, dict):
            details = result.get('results', result)
            if isinstance(details, dict) and details.get('limitation'):
                output.append('- **Calculation limitation:** ' + clean(details['limitation']))
        if calculation.get('limitations'):
            output.append('- **Calculation assumptions/limits:** ' + clean(calculation['limitations']))
    output.append('')


def recommendations(output, record, mode):
    section(output, 'Priorities and next steps')
    values = record['recommendations'] or record['diagnosis']
    if not values:
        output.extend(['No reviewed recommendations supplied. Collect decision-critical evidence before filling priorities.', ''])
    for i, item in enumerate(values[:3], 1):
        output.extend([f'### {i}. {clean(item.get("title", item.get("issue")))}', ''])
        fields = [('problem', 'Problem'), ('evidence', 'Evidence'), ('change', 'Recommended change'),
                  ('mechanism', 'Why it could help'), ('confidence', 'Evidence level'), ('rationale', 'Reason and limitations'),
                  ('owner', 'Responsible role'), ('timing', 'Timing'), ('dependencies', 'Dependencies'),
                  ('one_time_cost', 'One-time cost'), ('recurring_cost', 'Recurring cost'), ('hours', 'Time required'),
                  ('measure', 'Measure'), ('baseline', 'Baseline'), ('target', 'Target'), ('review', 'Review date'),
                  ('stop_condition', 'Stop or adjust if')]
        for key, label in fields:
            output.append(f'**{label}:** {clean(item.get(key))}')
        # Material alternative explanations are visible to owners as well as consultants.
        output.append('**Alternative explanations:** ' + clean(item.get('alternatives')))
        if mode == 'consultant':
            output.append('**Diagnostic questions:** ' + clean(item.get('questions')))
        output.append('')


def actions(output, record):
    section(output, 'Actions and next review')
    output.extend(table(['Action', 'Owner', 'Due/phase', 'Status', 'Budget', 'Hours', 'Dependency', 'Measure', 'Review', 'Stop condition'], [
        (x.get('action', x.get('title')), x.get('owner'), x.get('due_date', x.get('phase')), x.get('status'),
         x.get('budget', x.get('cost')), x.get('hours'), x.get('dependencies'), x.get('measure'),
         x.get('review'), x.get('stop_condition')) for x in record['actions']]))
    output.extend(['**Next review:** ' + clean(record['next_review']),
                   'A review date is a plan; no reminder or external action is activated by this report.', ''])


def scalar_rows(value, prefix=''):
    result = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'limitation':
                continue
            path = f'{prefix}.{key}' if prefix else key
            result.extend(scalar_rows(item, path))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            result.extend(scalar_rows(item, f'{prefix}[{i}]'))
    else:
        result.append((prefix, value))
    return result


def calculations(output, record, mode):
    section(output, 'Financial models and scenarios')
    if not record['calculations']:
        output.extend(['No executed financial model supplied; a report heading does not imply a calculation occurred.', ''])
    for item in record['calculations']:
        output.extend(['### ' + clean(item.get('label', item.get('model', item.get('id')))), '',
                       '**Source references:** ' + clean(item.get('source_refs')), '',
                       '**Input status:** ' + clean(item.get('evidence_status')), ''])
        output.extend(table(['Input field', 'Value'], scalar_rows(item.get('input', {}))))
        result = item.get('output', {})
        context = result.get('context', {}) if isinstance(result, dict) else {}
        output.append('**Currency/period/context:** ' + clean(context))
        details = result.get('results', result) if isinstance(result, dict) else result
        output.extend(table(['Calculated field', 'Value'], scalar_rows(details)))


def metrics(output, record):
    section(output, 'Performance against baseline')
    rows = []
    for item in record['metrics']:
        baseline, actual = item.get('baseline'), item.get('actual')
        absolute = relative = None
        try:
            if baseline is not None and actual is not None and not isinstance(baseline, bool) and not isinstance(actual, bool):
                b, a = Decimal(str(baseline)), Decimal(str(actual))
                if b.is_finite() and a.is_finite():
                    absolute = str(a - b)
                    relative = str((a - b) / b) if b else 'Undefined — zero baseline'
        except (InvalidOperation, ValueError):
            pass
        rows.append((item.get('name'), item.get('definition'), item.get('unit'), baseline,
                     item.get('target'), actual, absolute, relative, item.get('source'), item.get('period')))
    output.extend(table(['Metric', 'Definition', 'Unit', 'Baseline', 'Target', 'Actual', 'Absolute change', 'Relative change (fraction)', 'Source', 'Period'], rows))
    output.append('Compare like periods/cohorts and rate units. Observed change alone does not establish causation.\n')


def render(value, mode='owner', kind='assessment'):
    if mode not in ('owner', 'consultant') or kind not in KINDS:
        raise ValueError('Invalid report mode/kind')
    record = normalize_record(value)
    profile = record['profile']
    output = ['# ' + KINDS[kind], '', '**Business:** ' + clean(profile['business_name']),
              '**Client:** ' + clean(record.get('client_id')) + ' · **Record version:** ' + clean(record.get('version')),
              '**Source period:** ' + clean(profile.get('period')) + ' · **Currency:** ' + clean(profile.get('currency')),
              '**Mode:** ' + mode + ' · **Record updated:** ' + clean(record.get('updated_at')), '']
    section(output, 'Goal and constraints')
    output.extend([clean(profile.get('goal')), '', '**Constraints:** ' + clean(profile.get('constraints')), ''])
    considerations(output, record)
    if kind == 'assessment':
        section(output, 'Business snapshot and diagnosis')
        output.extend(table(['Industry', 'Territory', 'Business model', 'Capacity'], [
            (profile.get('industry'), profile.get('territory'), profile.get('business_model'), profile.get('capacity'))]))
        output.extend(table(['Issue', 'Likely cause', 'Evidence/alternative', 'Validation test'], [
            (x.get('issue', x.get('title')), x.get('likely_cause'), x.get('evidence'), x.get('test')) for x in record['diagnosis']]))
    elif kind == 'pricing':
        calculations(output, record, mode)
        output.append('Contribution, allocated operating result and collected cash use different cost/timing definitions.\n')
    elif kind == 'local':
        section(output, 'Market sources and comparable offers')
        output.extend(table(['Business/source', 'Territory/scope', 'Observed price', 'Unit/inclusions', 'Source', 'Reference/access dates', 'Limits'], [
            (x.get('name'), x.get('scope', x.get('territory')), x.get('price'), x.get('unit'),
             x.get('source', x.get('url')), {'reference': x.get('reference_date', x.get('date')), 'access': x.get('access_date')},
             x.get('limitations')) for x in record['market_research']]))
        output.append('Unpublished prices remain unknown; observations and opportunity hypotheses must be distinguished.\n')
    elif kind == 'meeting':
        section(output, 'Meeting decisions and agenda')
        meeting = record['meeting']
        output.append('**Objective:** ' + clean(meeting.get('objective')))
        for title in ('decisions_required', 'agenda', 'questions'):
            output.extend(['**' + title.replace('_', ' ').title() + ':** ' + clean(meeting.get(title)), ''])
        output.append('Draft agenda; listed decisions are not recorded agreements.\n')
    elif kind == 'plan':
        section(output, 'Implementation sequence')
        output.extend(['**Horizon:** ' + clean(record['plan'].get('horizon_days')) + ' days',
                       '**Phases/dependencies:** ' + clean(record['plan'].get('phases')), ''])
        metrics(output, record)
    elif kind == 'progress':
        metrics(output, record)
        section(output, 'Experiments, decisions and outcomes')
        output.extend(table(['Experiment', 'Status/result', 'Limits', 'Next decision'], [
            (x.get('name', x.get('id')), x.get('result', x.get('status')), x.get('limitations'), x.get('decision')) for x in record['experiments']]))
        output.extend(table(['Decision', 'Reason', 'Evidence', 'Date'], [
            (x.get('decision'), x.get('reason'), x.get('evidence_refs'), x.get('recorded_at')) for x in record['decisions']]))
    recommendations(output, record, mode)
    actions(output, record)
    for item in record['report_sections']:
        section(output, clean(item.get('title')))
        output.extend([clean(item.get('body')), ''])
    if mode == 'consultant':
        section(output, 'Consultant trace and readiness')
        output.extend([clean(record['sources']), '', clean(readiness(record)), ''])
    return '\n'.join(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('owner', 'consultant'), default='owner')
    parser.add_argument('--kind', choices=tuple(KINDS), default='assessment')
    args = parser.parse_args()
    try:
        print(render(json.load(sys.stdin), args.mode, args.kind))
    except (ValueError, TypeError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        sys.exit(2)
