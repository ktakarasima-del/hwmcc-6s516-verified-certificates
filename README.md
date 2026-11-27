# Machine-Checked Unsatisfiability Certificates for HWMCC 6s516

Two proof files certify unsatisfiability of the same original CNF, `hwmcc15deep-6s516r-k18-sc2017.cnf.xz`. It has 51,996 variables and 147,556 clauses. VeriPB 3.0.2 checked the first proof and CakePB CP2026 checked its kernel form.

The [Zenodo dataset](https://zenodo.org/records/24485477) is the canonical release. Cite [DOI 10.5281/zenodo.24485477](https://doi.org/10.5281/zenodo.24485477).

[Dataset documentation](zenodo/README.md) · [日本語の説明](zenodo/README.ja.md) · [Manifest](zenodo/MANIFEST.json)

## Files hosted on Zenodo

- [hwmcc_6s516_veripb.pbp.gz](https://zenodo.org/records/24485477/files/hwmcc_6s516_veripb.pbp.gz?download=1)
- [hwmcc_6s516_cakepb.pbp.gz](https://zenodo.org/records/24485477/files/hwmcc_6s516_cakepb.pbp.gz?download=1)

## Verify the release

Download every file linked above into the `zenodo/` directory of this repository. From the repository root, use Python 3.11 or later to check the complete release.

```sh
python zenodo/verify_certificates.py --bundle zenodo --checksums-only
```

For replay against the official benchmark inputs, follow the [verification instructions](zenodo/README.md).

## License and citation

Generated data and documentation are licensed under CC BY 4.0. The public verifier is MIT-licensed. See the [license](zenodo/LICENSE), [third-party notices](zenodo/THIRD_PARTY_NOTICES.md) and [citation file](CITATION.cff).
