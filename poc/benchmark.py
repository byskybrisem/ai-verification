"""No key or prior results needed. Use a fresh interpreter and an engine-only copy."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import shutil
import tempfile

BASE = Path(__file__).resolve().parent
WORKER = """
import sys,json
sys.path.insert(0,'.')
from engine import verify
for line in sys.stdin:
    try:
        result = verify(**json.loads(line))
    except Exception as err:
        result = dict(error=type(err).__name__, supported=False, findings=[])
    print(json.dumps(result),flush=True)
"""


def run(path):
    cases = json.loads(path.read_bytes())['cases']
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate id')
    payload = [{k:c[k] for k in ('task','ai_output','evidence')} for c in cases]
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / 'engine'
        dest.mkdir()
        for src in (BASE / 'engine').glob('*.py'):
            shutil.copyfile(src, dest / src.name)
        output = subprocess.run([sys.executable, '-ISB', '-c', WORKER],
                                cwd=tmp, env={}, check=True, timeout=60,
                                input=''.join(json.dumps(p)+'\n' for p in payload),
                                capture_output=True, text=True)
        results = list(map(json.loads, output.stdout.splitlines()))
    return dict(inputs_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                results={c['id']:r for c,r in zip(cases,results,strict=True)})


if __name__ == '__main__':
    result = run(Path(sys.argv[1]) if len(sys.argv)>1 else BASE/'inputs.json')
    (BASE/'predictions.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(result['results']), 'vaka işlendi')
