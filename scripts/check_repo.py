#!/usr/bin/env python3
"""Check local Markdown links and common private-data patterns in public files."""
import re
import ipaddress
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


EXCLUDED = {'.git', '.tools', '.lab', '.venv', '__pycache__'}
FORBIDDEN_SUFFIXES = {'.pem', '.key', '.p12', '.pfx', '.pcap', '.pcapng', '.tfstate', '.tfplan'}
PATTERNS = {
    'personal home path': re.compile(r'/(?:Users|home)/[A-Za-z0-9_.-]+'),
    'private key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'access token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[A-Z0-9]{16})\b'),
}
EMAIL = re.compile(r'\b[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\b')
LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)(?:\s+"[^"]*")?\)')


def is_example_domain(domain):
    if domain in {'example.com', 'example.org', 'example.net', 'example.invalid'}:
        return True
    try:
        address = ipaddress.ip_address(domain)
    except ValueError:
        return False
    return any(address in ipaddress.ip_network(cidr)
               for cidr in ('192.0.2.0/24', '198.51.100.0/24', '203.0.113.0/24'))


def is_forbidden(path):
    return (path.name == 'kubeconfig' or path.name == '.env'
            or path.name.startswith('.env.') or path.name.startswith('credentials')
            or path.suffix in FORBIDDEN_SUFFIXES or '.tfstate.' in path.name)


def check_tree(root, paths=None):
    root = root.resolve()
    if paths is None:
        paths = [p.relative_to(root) for p in root.rglob('*')
                 if not any(part in EXCLUDED for part in p.relative_to(root).parts)
                 and (p.is_file() or p.is_symlink())]
    findings = []
    for relative in sorted(paths):
        path = root / relative
        if path.is_symlink():
            findings.append(f'{relative}: symlink is not a public source file')
            continue
        if is_forbidden(relative):
            findings.append(f'{relative}: forbidden file type')
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            findings.append(f'{relative}: unexpected binary file')
            continue
        for line_no, line in enumerate(content.splitlines(), 1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append(f'{relative}:{line_no}: {label}')
            for email in EMAIL.finditer(line):
                domain = email.group(1).lower()
                if not is_example_domain(domain):
                    findings.append(f'{relative}:{line_no}: non-example email')
            if path.suffix == '.md':
                for link in LINK.finditer(line):
                    target = urlsplit(link.group(1).strip('<>'))
                    if target.scheme or target.netloc or not target.path:
                        continue
                    destination = path.parent / unquote(target.path)
                    if not destination.exists():
                        findings.append(f'{relative}:{line_no}: missing link {target.path}')
    return findings


def public_paths(root):
    # Include tracked ignored files so an accidentally staged credential fails CI.
    result = subprocess.run(
        ['git', '-C', str(root), 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
        capture_output=True, check=False,
    )
    if result.returncode:
        return None
    return sorted({Path(name.decode()) for name in result.stdout.split(b'\0') if name})


def main():
    root = Path(__file__).resolve().parents[1]
    findings = check_tree(root, public_paths(root))
    for finding in findings:
        print(finding)
    if findings:
        raise SystemExit(1)
    print('PASS: local document targets and common private-data patterns')


if __name__ == '__main__':
    main()
