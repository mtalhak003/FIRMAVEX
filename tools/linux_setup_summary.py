"""Render the Linux download check from the tested Actions upload and installer."""
import re
import sys


def render(revision, artifact, zip_sha, setup_sha):
    # Only fixed-format identifiers may enter the Markdown or shell block.
    if not (re.fullmatch('[a-f0-9]{40}', revision) and re.fullmatch('[1-9][0-9]*', artifact)
            and all(re.fullmatch('[a-f0-9]{64}', value) for value in (zip_sha, setup_sha))):
        raise ValueError('Invalid revision, artifact ID or SHA-256 digest')
    return f"""### Linux trial installer (unsigned)

Revision `{revision}` · artifact `{artifact}`

Download ZIP SHA-256 `{zip_sha}`

FIRMAVEX-Setup.pyz SHA-256 `{setup_sha}`

#### Verify this download

Use a trusted revision after all required checks pass. Download
`firmavex-linux-setup-{revision}.zip` and open a terminal in its folder.
This checks both files and saves a private copy without running the installer.

```bash
python3 -IS - <<'PY'
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile

archive = Path('firmavex-linux-setup-{revision}.zip')
if archive.is_symlink() or not archive.is_file():
    raise SystemExit('Keep the original ZIP name and run this in its download folder.')
limit = 32 * 1024 * 1024
with archive.open('rb') as stream:
    data = stream.read(limit + 1)
if len(data) > limit or sha256(data).hexdigest() != '{zip_sha}':
    raise SystemExit('ZIP mismatch. Stop and check the download and Actions run.')
name = 'FIRMAVEX-Setup.pyz'
with ZipFile(BytesIO(data)) as package:
    if package.namelist() != [name] or not 0 < package.getinfo(name).file_size <= limit:
        raise SystemExit('Unexpected ZIP contents. Stop here.')
    setup = package.read(name)
if sha256(setup).hexdigest() != '{setup_sha}':
    raise SystemExit('Installer mismatch. Stop here.')
folder = Path(mkdtemp(prefix='firmavex-setup.', dir=Path.home()))
with (folder / name).open('xb') as stream:
    stream.write(setup)
print('Verified installer folder:', folder)
PY
```

In the verified folder, run `python3 -IS FIRMAVEX-Setup.pyz --info`.
Compare the printed revision above before proceeding with the Linux trial guide."""


if __name__ == '__main__':
    print(render(*sys.argv[1:]))
