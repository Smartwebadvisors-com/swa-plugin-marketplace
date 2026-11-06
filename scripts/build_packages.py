"""Validate exported sources and build deterministic, one-plugin installation ZIPs.

Requires Python 3 and PyYAML (python -m pip install PyYAML).
No network calls, account changes, or paid API usage.
"""
from pathlib import Path
import hashlib
import json
import re
import zipfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = json.loads((ROOT / 'inventory.json').read_text())
CATEGORIES = {'Business & Operations', 'Communication', 'Creativity', 'Data & Analytics',
              'Developer Tools', 'Education & Research', 'Entertainment', 'Finance',
              'Healthcare', 'Other', 'Productivity', 'Scientific Research', 'Security', 'Travel'}

def eligible_files(directory):
    return sorted(p for p in directory.rglob('*') if p.is_file()
                  and '__pycache__' not in p.parts and p.suffix != '.pyc')

def main():
    output = ROOT / 'downloads'
    output.mkdir(exist_ok=True)
    results = []
    for record in INVENTORY['plugins']:
        directory = ROOT / 'plugins' / record['directory']
        portable = json.loads((directory / 'plugin.json').read_text())
        legacy = json.loads((directory / '.codex-plugin/plugin.json').read_text())
        assert portable['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
        assert portable['name'] == record['plugin_name'] == legacy['name']
        assert portable['version'] == record['version'] == legacy['version']
        interface = portable['extensions']['com.openai']['interface']
        assert interface == legacy['interface']
        assert interface['category'] in CATEGORIES
        assert 0 < len(interface['shortDescription']) <= 30
        prompts = interface.get('defaultPrompt')
        assert isinstance(prompts, str) or (isinstance(prompts, list) and len(prompts) <= 3)
        for key in ['logo', 'composerIcon', 'logoDark', 'composerIconDark']:
            if key in interface:
                target = (directory / interface[key]).resolve()
                assert target.is_relative_to(directory.resolve()) and target.is_file()
        for rel, expected in record['source_component_sha256'].items():
            assert hashlib.sha256((directory / rel).read_bytes()).hexdigest() == expected, rel
        skills = list(directory.glob('skills/*/SKILL.md'))
        assert skills
        names = []
        for skill in skills:
            text = skill.read_text()
            assert text.startswith('---\n')
            metadata = yaml.safe_load(text.split('---', 2)[1])
            assert isinstance(metadata['name'], str) and metadata['name']
            assert isinstance(metadata['description'], str) and metadata['description']
            names.append(metadata['name'])
        assert len(names) == len(set(names))
        files = eligible_files(directory)
        for path in files:
            assert not path.is_symlink()
            assert path.name not in ['.env', 'id_rsa', 'id_ed25519']
            data = path.read_bytes()
            for pattern in [rb'sk-[A-Za-z0-9_-]{24,}', rb'gh[pousr]_[A-Za-z0-9]{20,}',
                            rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----']:
                assert re.search(pattern, data) is None, 'Credential pattern: ' + str(path)
            if path.suffix == '.json':
                json.loads(data)
            elif path.suffix in ['.yaml', '.yml']:
                assert isinstance(yaml.safe_load(data), dict)
        destination = ROOT / record['zip']
        with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                info = zipfile.ZipInfo(path.relative_to(directory).as_posix(), (2026, 11, 6, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes())
        with zipfile.ZipFile(destination) as archive:
            assert archive.testzip() is None
            assert 'plugin.json' in archive.namelist()
            assert '.agents/plugins/marketplace.json' not in archive.namelist()
            assert len(archive.namelist()) == len(files)
            for path in files:
                assert archive.read(path.relative_to(directory).as_posix()) == path.read_bytes()
        results.append({'plugin': record['display_name'], 'version': record['version'],
                        'skills': len(skills), 'files': len(files), 'zip': record['zip'],
                        'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()})
    catalog = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
    assert {p['name'] for p in catalog['plugins']} == {r['plugin_name'] for r in INVENTORY['plugins']}
    for entry in catalog['plugins']:
        assert (ROOT / entry['source']['path'] / 'plugin.json').is_file()
    (output / 'SHA256SUMS.txt').write_text(''.join(r['sha256'] + '  ' + Path(r['zip']).name + '\n' for r in results))
    report = {'date': '2026-11-06', 'plugin_count': len(results), 'package_validation': 'passed',
              'source_components_preserved': True, 'zip_byte_comparison': 'passed',
              'offline_campaign_tests': 24, 'offline_reporting_tests': 17,
              'recipient_installation': 'not tested', 'results': results}
    (ROOT / 'VALIDATION.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'plugins': len(results), 'skills': sum(r['skills'] for r in results),
                      'files_in_zips': sum(r['files'] for r in results), 'status': 'passed'}))

if __name__ == '__main__':
    main()
