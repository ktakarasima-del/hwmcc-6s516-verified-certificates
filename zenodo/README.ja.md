# HWMCC 6s516の機械検証済みUNSAT証明

SAT Competition 2022の公開ベンチマーク `hwmcc15deep-6s516r-k18-sc2017.cnf.xz` に含まれる元DIMACS CNFの反証を収録しています。変数は51,996、節は147,556です。 [元データ](https://zenodo.org/records/11428010)

| ファイル | 元CNFでの検査結果 | 圧縮後のバイト数 |
|---|---|---:|
| `hwmcc_6s516_veripb.pbp.gz` | VeriPB 3.0.2でUNSATを確認 | 803,088,183 |
| `hwmcc_6s516_cakepb.pbp.gz` | CakePB CP2026でUNSATを確認 | 802,396,450 |

二つの形式で同じ元CNFを検証できます。CakePB用のカーネル形式はVeriPBで生成しました。
圧縮前後のSHA-256とサイズは `MANIFEST.json` にあります。検査結果の対象はこのベンチマーク1件です。

## 再検証

Python 3.11以降で `python verify_certificates.py --checksums-only` を実行し、ファイルのSHA-256を照合できます。
証明を再生する場合は、x86-64 LinuxまたはWSL2で、二つの検証器と `gzip` を用意します。 [検証器の説明](https://satcompetition.github.io/2026/downloads/checkers/veripb.pdf)

```text
python3 verify_certificates.py --fetch-original --veripb /path/to/veripb --cakepb /path/to/cake_pb_cnf
```

`--fetch-original` は元データのZIPから必要な713,156バイトを取得します。
入手済みの場合は `--original /path/to/benchmark.cnf.xz` に置き換えます。元のCNFまたは公式ZIPも使用できます。
VeriPB用の証明は展開すると4.14 GBです。Linuxでは既定でメモリに置き、`--scratch-dir` を指定するとディスクに展開します。
検査にはIntel Core i7-13700H、RAM 64 GBのPCのWSL2 Ubuntu 24.04を使用しました。
CakePBの実行設定はヒープ20,480 MiB、スタック1,024 MiBです。

[ライセンス](LICENSE) · [第三者資料とツール](THIRD_PARTY_NOTICES.md)
