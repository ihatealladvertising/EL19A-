# WO90265 V4 callback CFG Base64 mirror manifest

These four repository files contain the Base64 text encoding of the corresponding gzip byte streams. They are text mirrors, not directly gzip-readable files. Decode Base64 first, then gunzip.

| Base64 repository file | Decoded gzip size | Decoded gzip SHA-256 |
|---|---:|---|
| EL19A_WO90265_CALLBACK_INDIRECT_TARGET_RESOLUTION_V1.tsv.gz.b64 | 5,403 bytes | 515516fffd2fa4adc871b3b42d798d138cb6f5b03a9fbd3528d5f29da1436f3e |
| EL19A_WO90265_CALLBACK_122_CFG_PER_ROOT_V1.tsv.gz.b64 | 5,119 bytes | 26a358b8a51d059591972a96da8f342fe237b43ebcf3913d9040b647196d581e |
| EL19A_WO90265_CALLBACK_122_EDGE_KINDS_V1.json.gz.b64 | 265 bytes | f86263873e7f0ef6296e0e77c852c2a8412100794d24db181ef08f5a71a49e95 |
| EL19A_WO90265_CALLBACK_122_CFG_SUMMARY_V1.json.gz.b64 | 3,300 bytes | e2339096e06e2c783ce4ae3def4ba3c167723ddd87344663ddaf7aa5a3c675d2 |

## Decode all four with Python

Run in the directory containing the four .b64 files:

```python
from pathlib import Path
import base64, gzip, hashlib

items = [
    ("EL19A_WO90265_CALLBACK_INDIRECT_TARGET_RESOLUTION_V1.tsv.gz.b64",
     "EL19A_WO90265_CALLBACK_INDIRECT_TARGET_RESOLUTION_V1.tsv.gz",
     "515516fffd2fa4adc871b3b42d798d138cb6f5b03a9fbd3528d5f29da1436f3e"),
    ("EL19A_WO90265_CALLBACK_122_CFG_PER_ROOT_V1.tsv.gz.b64",
     "EL19A_WO90265_CALLBACK_122_CFG_PER_ROOT_V1.tsv.gz",
     "26a358b8a51d059591972a96da8f342fe237b43ebcf3913d9040b647196d581e"),
    ("EL19A_WO90265_CALLBACK_122_EDGE_KINDS_V1.json.gz.b64",
     "EL19A_WO90265_CALLBACK_122_EDGE_KINDS_V1.json.gz",
     "f86263873e7f0ef6296e0e77c852c2a8412100794d24db181ef08f5a71a49e95"),
    ("EL19A_WO90265_CALLBACK_122_CFG_SUMMARY_V1.json.gz.b64",
     "EL19A_WO90265_CALLBACK_122_CFG_SUMMARY_V1.json.gz",
     "e2339096e06e2c783ce4ae3def4ba3c167723ddd87344663ddaf7aa5a3c675d2"),
]

for source, output, expected_sha256 in items:
    raw = base64.b64decode(Path(source).read_text(encoding="ascii"))
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"SHA-256 mismatch: {source}: {actual}")
    Path(output).write_bytes(raw)
    # Validate gzip integrity and print decompressed size.
    decoded = gzip.decompress(raw)
    print(output, len(raw), len(decoded), actual)
```

## Compact graph and full expansions

The compact binary transfer graph is supplied separately as the local attachment EL19A_WO90265_CALLBACK_122_CONTROL_EDGES_V1.bin.gz (94,231 bytes; SHA-256 a8a0ab68337c764d11220f4ebeacfcadbdecf131dae0555d7c457808fcb2db8e). It is an EL19CFG4 gzip stream with 65,879 unique control-transfer edges and explicit root memberships for slots 1..122. The edge-kind ID map is included above.

The full root-specific edge expansion, including ordinary fallthrough, is supplied locally as EL19A_WO90265_CALLBACK_122_FULL_EDGE_EXPANSION_V1.tsv.gz (SHA-256 96079840bb511b2ac3a0903232fb66f02d5f25778ca3e8d00afaa8c55ca3bbd5). The full per-root JSONL expansion is EL19A_WO90265_CALLBACK_122_PER_ROOT_FULL_V1.jsonl.gz (SHA-256 0fda82d63908e3202c04c96c3bfe2fa00673d7b5609236fd66a2d5ef909d7229).

The V4 per-root ledger and target-resolution TSV are the authoritative root counts and indirect target identities. Static branch feasibility is not solved. The two exact target EAs 0x224A0 and 0x497D8 remain terminal leaves under the pinned LST classifications, not expanded function bodies.
