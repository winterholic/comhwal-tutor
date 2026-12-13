# Offline dependency integrity and Windows installation evidence
Development only. On a reviewed Python 3.11 x64 machine for the target OS, download the exact pinned wheels into a new directory, seal and retain the printed SHA-256 separately:
```powershell
python -m pip --isolated download --only-binary=:all: --no-deps -r requirements-lock-py311.txt --dest wheelhouse
python scripts/wheelhouse.py seal --directory wheelhouse
python scripts/wheelhouse.py verify --directory wheelhouse --manifest-sha256 <retained SHA256>
.\scripts\student-windows.ps1 -Action Setup -Wheelhouse .\wheelhouse -ManifestSha256 <retained SHA256>
```
Use the manifest digest from an independently trusted review or transfer channel, not a digest supplied by an untrusted bundle. Verify exact version set, platform, lock identity, wheel identities, bytes and hashes, and hashed requirements; pip additionally checks wheel hashes during offline installation with --no-index. Wheelhouse is platform-specific; prepare Windows wheels on Windows. This detects alterations relative to a trusted manifest, not a compromised package at download time. No signed or independently approved wheel digest is claimed. Default online Setup remains development-only. Do not publish or redistribute this wheelhouse before review.
CI generates local wheelhouses, installs via hashes, retains manifests and license evidence for human review, and exercises the Windows student Setup and Check with isolated paths and no Claude/Office invocation. License evidence copies installed notice/license files from distribution metadata and marks each package pending; it is not a license grant, compatibility decision or complete native-component inventory. A separate vulnerability assessment and actual license/notice text review remain required. Artifacts are CI evidence, not a public installer.
