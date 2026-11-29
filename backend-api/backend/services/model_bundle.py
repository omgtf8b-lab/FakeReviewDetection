"""Validate a proposed Colab bundle without deserializing executable model files."""
import hashlib
import json
from pathlib import Path


def audit_bundle(root):
    root=Path(root).resolve()
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if not isinstance(manifest,dict):raise ValueError('Manifest must be an object')
    for key in ('model_version','languages','task','labels','runtime_dependencies','files','calibrated'):
        if key not in manifest:raise ValueError('Missing bundle field: '+key)
    if not isinstance(manifest['model_version'],str) or not manifest['model_version'].strip():
        raise ValueError('model_version must be a nonempty string')
    if manifest['task'] not in ('review_spam','review_OR_CG'):
        raise ValueError('Unsupported review classification task')
    if not isinstance(manifest['calibrated'],bool):raise ValueError('calibrated must be boolean')
    if not manifest['languages'] or not manifest['labels'] or not manifest['files']:
        raise ValueError('Empty language, label or file contract')
    languages=manifest['languages']
    if (not isinstance(languages,list) or any(not isinstance(x,str) or not x.strip() for x in languages)
            or len(set(languages))!=len(languages)):
        raise ValueError('languages must be distinct nonempty strings')
    labels=manifest['labels']
    if (not isinstance(labels,dict) or any(not isinstance(k,str) or not k.strip()
            or not isinstance(v,str) or not v.strip() for k,v in labels.items())
            or len(set(labels.values()))!=len(labels)):
        raise ValueError('labels must have distinct nonempty names')
    dependencies=manifest['runtime_dependencies']
    if not isinstance(dependencies,dict) or any(not isinstance(k,str) or not k.strip()
            or not isinstance(v,str) or not v.strip() for k,v in dependencies.items()):
        raise ValueError('runtime_dependencies must map package names to versions')
    if not isinstance(manifest['files'],dict):raise ValueError('files must map paths to SHA-256')
    for name,expected in manifest['files'].items():
        if not isinstance(name,str) or not name.strip():raise ValueError('Invalid artifact path')
        if (not isinstance(expected,str) or len(expected)!=64
                or any(c not in '0123456789abcdef' for c in expected)):
            raise ValueError('Invalid artifact SHA-256')
        path=(root/name).resolve()
        if not path.is_relative_to(root) or not path.is_file() or Path(name).is_absolute():
            raise ValueError('Artifact path is outside bundle or missing')
        # Resolve every component, preventing symlink escapes as well as ../ paths.
        digest=hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
        if digest.hexdigest()!=expected:raise ValueError('Artifact checksum mismatch: '+name)
    return {'integrity_ok':True,'model_version':manifest['model_version'],
            'languages':manifest['languages'],'task':manifest['task'],
            'calibrated':manifest['calibrated'],'files_checked':len(manifest['files']),
            'inference_validated':False,'deployment_approved':False}
