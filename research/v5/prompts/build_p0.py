from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
expected={'RULES_4.5.1.md':'3bc5dd59d21542e607c76688e10c818388b3e5462618fb62d346a6d9a4963999','EVALUATION_v1.md':'8ed26b6b33186fd2da793397964f116be2243dab4996b3fdc6d549318dfd0722'}
parts=[]
for name,digest in expected.items():
 b=(root/name).read_bytes()
 if hashlib.sha256(b).hexdigest()!=digest: raise SystemExit('hash mismatch: '+name)
 parts.append(b)
parts.append(Path(__file__).with_name('P0_FULL.md').read_bytes())
Path(sys.argv[2]).write_bytes(b'\n\n'.join(parts))
