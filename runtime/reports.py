"""Validate scanner JSON emitted on stdout by a reviewed command."""
import json


def validate(kind, raw):
    report = json.loads(raw)
    if kind == 'gitleaks':
        if type(report) is not list:
            raise ValueError('Expected findings array')
        return len(report)
    if kind == 'semgrep':
        if (not isinstance(report, dict) or report.get('errors') != []
                or not isinstance(report.get('results'), list)
                or not isinstance(report.get('paths'), dict)
                or not isinstance(report['paths'].get('scanned'), list)
                or not report['paths']['scanned']
                or not all(isinstance(p,str) and p for p in report['paths']['scanned'])):
            raise ValueError('Incomplete Semgrep report')
        return len(report['results'])
    if kind in ('trivy-config','trivy-dependency'):
        cls, field = ('config','Misconfigurations') if kind == 'trivy-config' else ('lang-pkgs','Vulnerabilities')
        if not isinstance(report,dict) or report.get('SchemaVersion') != 2 or not isinstance(report.get('Results'),list):
            raise ValueError('Incomplete Trivy report')
        accepted = {cls,'os-pkgs'} if kind == 'trivy-dependency' else {cls}
        targets = [r for r in report['Results'] if isinstance(r,dict) and r.get('Class') in accepted]
        if not targets or any(not r.get('Target') or not isinstance(r.get(field,[]),list) for r in targets):
            raise ValueError('Missing scan coverage')
        return sum(len(r.get(field,[])) for r in targets)
    raise ValueError('Unsupported report type')


FORMATS = {'secret_history':'gitleaks','secret_tree':'gitleaks','sast':'semgrep',
           'dependency':'trivy-dependency','config':'trivy-config'}

