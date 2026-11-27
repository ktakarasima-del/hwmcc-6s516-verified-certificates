# Machine-Checked Unsatisfiability Certificates for HWMCC 6s516

This dataset contains two machine-checkable proof files of unsatisfiability for the original
DIMACS CNF in `hwmcc15deep-6s516r-k18-sc2017.cnf.xz` (51,996 variables, 147,556 clauses).
The original benchmark is available from the SAT Competition 2022 Main Track Benchmarks. [Source dataset](https://zenodo.org/records/11428010)

| Archive | Check result on the original CNF | Compressed bytes |
|---|---|---:|
| `hwmcc_6s516_veripb.pbp.gz` | VeriPB 3.0.2, verified UNSAT | 803,088,183 |
| `hwmcc_6s516_cakepb.pbp.gz` | CakePB CP2026, verified UNSAT | 802,396,450 |

Both proof formats certify the same input. The CakePB proof is the kernel-form certificate
elaborated by VeriPB. `MANIFEST.json` gives exact compressed and uncompressed identities.
The verification results concern this single benchmark.

## Verify

For file integrity, run `python verify_certificates.py --checksums-only`. This uses Python 3.11 or newer.

To replay both checker results, install the named checkers on x86-64 Linux or WSL2 and ensure
`gzip` is available. Obtain the checkers from their upstream projects. [VeriPB](https://gitlab.com/MIAOresearch/software/VeriPB) · [CakePB](https://gitlab.com/MIAOresearch/software/cakepb) · [Checker documentation](https://satcompetition.github.io/2026/downloads/checkers/veripb.pdf)

```text
python3 verify_certificates.py --fetch-original --veripb /path/to/veripb --cakepb /path/to/cake_pb_cnf
```

`--fetch-original` retrieves a pinned 713,156-byte range of the public ZIP. For offline use,
replace it with `--original /path/to/benchmark.cnf.xz`, the exact decompressed CNF, or the official ZIP.
The verifier checks the original CNF SHA-256 before calling either checker.
It stages the 4.14 GB VeriPB proof in memory on Linux. `--scratch-dir /path/to/work` uses disk instead.
The CakePB run used a 20,480 MiB heap setting and a 1,024 MiB stack setting.
The checks ran on an Intel Core i7-13700H computer with 64 GB of RAM, using x86-64 WSL2 Ubuntu 24.04.

[Japanese README](README.ja.md) · [Licenses](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
