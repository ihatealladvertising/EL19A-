# WO90344 Pattern-First Axis Benchmark V2 — Fresh Run Bundles

Source directory: `C:/Users/Vivian/AppData/Local/Temp/wo90344_fresh/`

Each bundle is archived as `<bundle>/<bundle>.tar.gz` to stay under GitHub's 100 MB per-file limit. The archive preserves the original bundle directory and file bytes, including `run_manifest.json`. The uncompressed `run_manifest.json`, `<bundle>.slice.json`, and `<bundle>.slice.json.sha256` are also next to each archive.

| Bundle | Archive SHA-256 | Manifest SHA-256 | Slice SHA-256 | Status | Strategy / Flow |
|---|---|---|---|---|---|
| `el19a_helper_bounded` | `34963c111a1ca8d2886a26cfe34870af485b8b73825a2f5c1a61b1207416e02c` | `d4e4794c22076801b0f1ba4bb605cfd23b210b5cea3fa2d0b82d4f47f5d6357b` | `25cc587b9f820495fb2c22fa8a29c03f4df33c325a30d6be7e3b4004d9f9e486` | `success` / exit `0` | `helper-first` / `bounded` |
| `el19a_helper_cfg` | `d06c121edf0cbe942e89b47005ed389a30b02af701db31fb4130d20471a86fd7` | `68e04a3ce6eef503713318528c79e1f60912fee7c67deba51c61f0cf93368618` | `d546d8f70999f78a4aa699143af35812f384e249124b2d1e05d72adc13ea617f` | `success` / exit `0` | `helper-first` / `cfg` |
| `el19a_hybrid_bounded` | `2c0ceb543046e61b21edd11eb1f39d59429ff0b6bbbb41a62e4d4139b780f70b` | `9ba1f8b60bb84a48ea654ad67e2c1243d054549232efa0c6142fc5b593c9e8fa` | `f03573066a665c57dcb6a35a64c40429c3ebc1d7069abe0d0d6982174524bf69` | `success` / exit `0` | `hybrid` / `bounded` |
| `el19a_hybrid_cfg` | `dd96b16e55f46ad2d28ca45fddc80d98863b7b1df8c729da8540516773f1e5ad` | `a850091869e53d96cb56f5a3e21ed23dc23e2dc97a0d60ac2af1c3f19452486e` | `44c3967c16aed051b981e8da9812378370c4d50ca45ceb57178ab03de881fde0` | `success` / exit `0` | `hybrid` / `cfg` |
| `el19a_pattern_first` | `e08a3dff65a9b239298ef396829e2a155d08acc0b5f7b2a2cd1adc12f1e21b3e` | `12973d1a271531ee42d3292c6054794139f338e8931c1f646982f99c08599793` | `9e447b8627a8911d5be1ce216f6ec49b779a3801ca057aca28e89b7828826967` | `success` / exit `0` | `pattern-first` / `None` |
| `el19a_vs_em43a_pattern` | `dd1f2ee77959a95409eaa3821ad5359818080d20b6692307e373e9de94973283` | `33a1d6e17cb35db80e7ccaff9a7aae7841c49af292e1b3ed7123bad31a197123` | `97318e7bc560ccddcbc1f6e62a6f8266bceeb411089d9f134d46c712af87156c` | `success` / exit `0` | `pattern-first` / `None` |
| `em43a_helper_bounded_alias` | `10b883ad97356ee0dda07fc08bb974ee24a712ee5b7f6df892003b2621f3e0b5` | `56e2b77ef04034301e665da118418ccf0b12e941195d1ec973b580ab39b4b026` | `8730ec05027a8101c6551e8e4f854d3a47825693eb74387caea545ddc2eba426` | `success` / exit `0` | `helper-first` / `bounded` |
| `em43a_helper_cfg_alias` | `cca8b74e33c1bc87d77434ab7a8bdc1fa1ecd3ed874cf7b00ac19cfeba7fea53` | `8c1729d4c0b6c451fe881a84134a49faf472f29acb3cef4d1cb11a6167e288dc` | `269d14d1229bd1fcaa7b9c3222cfd4b3ad6c4dfe84b2ee19b38a9d18dfe1de8e` | `success` / exit `0` | `helper-first` / `cfg` |
| `em43a_hybrid_cfg_alias` | `4f4e05d84ec40e9301699152a8cc90a1595ec2607b7193b679c418bfc3e18467` | `b7e7b3c5d231b84ea834a4d340779014f5731f4456fcbc967f817b4f6dfb70d3` | `12000b36ced7e7e64f252b11d934cfe25b4d4d6a64867ae1439f7dbbfa49ab7a` | `success` / exit `0` | `hybrid` / `cfg` |
| `em43a_pattern_first_alias` | `628e338b7cf49dc997bf2b8f13e806fb377f9efd389ba64c9552750a0470f4cc` | `7d5755dc95bcb3871473926f9410d55458623bb2988d0ce9dc744c6c178c1e1d` | `bb0840046169b835cc3bf5815852314b9e01067677e272b58ca17f6b832e0906` | `success` / exit `0` | `pattern-first` / `None` |
| `em43a_pattern_first_no_alias` | `867f2f5f6dfdffa2d53176d3d027069bd9da5a01c2eb9560c86aec9bdc7dda48` | `faead4ed38318aeb272ff322037a73b99e02dff5c1e7c288c94dcda7b96d3ce2` | `36dddc7bbfbf06726a63a4aa9c3416f4af9c1c3f2d176bb85bb3ab146155f740` | `success` / exit `0` | `pattern-first` / `None` |

## Manifest note

`el19a_vs_em43a_pattern/run_manifest.json` has two entries for `axis_cluster_registry.json`: a stale 68,799,138-byte entry (`5265637d…`) and the actual 419-byte entry (`b2dcc753…`). The file matches the actual entry and `stages.axis_cluster_registry.artifact_sha256`. The manifest is preserved as-is.
