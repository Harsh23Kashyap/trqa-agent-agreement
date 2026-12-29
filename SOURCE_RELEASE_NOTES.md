# Source release notes

This is the code and saved evidence for the TRQA agent-agreement study. It includes the derived summaries and validation records, source code, website and recorded local QA. It excludes private notes, contact records, benchmark per-question files, raw agent text and installed environments. No model weights are included.

Original results and protocol seals remain untouched in the private package. Publication copies have local filesystem paths replaced by portable paths where needed. Six copies also withhold benchmark identifiers, as disclosed in PUBLICATION_REDACTIONS.json. Its list-count redactions preserve the equality check, cohort size and canonical hashes; its identifier substitutions preserve numeric values and Boolean outcomes. DATA_AND_LICENSES.md retains the historical account and adds the current publication note.

These publication edits mean some original seal hashes do not match their public copies. The original seal records are retained as historical evidence and have not been regenerated. The release MANIFEST.sha256 checks the publication files only. It does not certify the original protocol seal or the scientific results.

The website projection checks the original expected hashes of shipped inputs and explicitly records private inputs as not shipped. Its success is a projection check, not a fresh execution of the agents or an independent validation of absent data. This release was prepared after 33 local Python tests, six actual browser-export checks and 43 configured browser checks passed. These checks do not replace a fresh scientific rerun. Hosted checks are pending deployment.

The complete source archive includes every file in this release. The optional compact code-and-summaries ZIP omits only QA screenshots; its download note lists those files. All scientific result records in the complete release remain in the compact bundle too.

The public-source build now explicitly checks both redacted AMENDMENT-4 validation records when the full records are withheld: nine validation records, thirteen shipped input hashes and twenty-one absent private inputs. All other projected scientific fields equal the private-package build. Six functional tests confirm that altered AMENDMENT-4 results, changed decision rules, a failed validation and a missing rerun record are rejected. The fresh public-source browser run passes 43 configured checks, including an actual export tied to its data hash. The first local Lighthouse report belongs to the earlier private-input build and is retained as historical evidence, not a fresh performance score for this release.

## Publication-copy hash pairs

| File | Original SHA-256 | Publication SHA-256 |
|---|---|---|
| AMENDMENT-1.md | `e0cbee0979c927e05c944379dd3aa8cd19d51e398a589f1a44ec080d290960a4` | `d794043e2cab7d54b849b66f8b12060d82b756db9ec100d0664c7a5ee2895896` |
| AMENDMENT-2.md | `fdde686294f0a55e525edfa34b53851991c47356670415ca51abe9c33d2fb66d` | `81b5a10f4ba5ed7424b7dcd80b468bed29ba820ac85072a3086a8c845e8fe39b` |
| AMENDMENT-3.md | `8831b1a2f0a536a82dace833d503d4e727fdbb1571dbe04a65166f9a09efd803` | `3cbf185d43ef19cb7b7a1fceeccd3ad78398b9b24feb51d4a513d748d80a09a5` |
| AMENDMENT-4.md | `adab3e9039213438dd8b6b839309f878b185336e15a3aa598c6a75bb448e6217` | `824b9def4672e267956c48ca3bb3740855f1e802af5765c1806f832df1f6af87` |
| DATA_AND_LICENSES.md | `e78d5f1f737da89feae8b8f261e0b9d7925292a9d06d2dd215b714fbfc782327` | `b32201d07beb8a54d5f0d3d4ceab5fe547f4a9cdc47af5db77fc6263a4532b11` |
| README.md | `9e64a0e305396adb36cb880ba60d68082946b6752a667c2125b16a67fecef985` | `ed61d6e863a9aadf1c2971c52187616cd9cc73cb3e3117f5bfe0f206a6e4cd74` |
| qa/qa-report.json | `9243d2e96fa0e83be9b7f6b53e3fdd97e7f7c14265f69760a00d27e674f5cdaa` | `031598f6c468172ab2bc59db5fef9eee8685109bae05a0621f3554c6e86a5621` |
| qa/screenshots/desktop-dark.png | `93203924428e9b94de5a05db53ae74b15b962af47a16622fe4e31b6bc7eef9dc` | `a82b59a55827736d31e180e46f3de4706b74f24aaf5fb4e89e7bd159f3827a3c` |
| qa/screenshots/desktop-expanded.png | `d7c31e7bd4b298c86c630d63fc657ce5570f506a9f7f543fe00869d752ba82e4` | `eb8c0dd455b16fef778529216d99457c2ebc4e38e7edf396372b084a13363149` |
| qa/screenshots/desktop-home.png | `c76aa5a05ddc0559fc81d10f676618f83c4afc7e9c2dfbe408353c0033d5049c` | `87c995435cc265b662a2dbe7254dd6f96085477aa0818b81018c62efb6b6da95` |
| qa/screenshots/desktop-light.png | `c76aa5a05ddc0559fc81d10f676618f83c4afc7e9c2dfbe408353c0033d5049c` | `8583a94bba7009ab16d14fb0d9d7ff31a84d7529f95f4d0fab54b32a4472f00b` |
| qa/screenshots/phone-expanded.png | `1c42535c89bfc7b9134fdcf1844433cbf285cba3f34c2a74257f09fb1595d138` | `ea697e72f0f7bd6d90f3f2b8997b6d27341332c9dee040d04373646738cb121d` |
| qa/screenshots/phone-home.png | `c71344a6eee0a4b2fb1b9cd59aca720664ce138b52cf727c66e894917e6c2f1b` | `24ce5d44d97689ebe7aec9790db55ba8a512f013c41240f7f1a1f75275ede07a` |
| qa/screenshots/phone-text-250.png | `fb2fd78280e941f7f5201951acdf4d948f98e731829d0be256eb01260e747a8b` | `6a40873731e7e2962e484f45ddca2013c6103491ac1a310f6fa83acb9744feaa` |
| qa/screenshots/step-answer-every-question.png | `debaf47ddc0eb0420b40f1e4ddf357bf79aecdfc303aef12a906997e4828a990` | `b7ae7c5d010a5d8a6204490fd0f3224fe3ad78915788e4f32b4ea51e5adf72ac` |
| qa/screenshots/step-back-to-the-agreement-score.png | `fdcd5e2f28f2c06070786b8d0594ff6135039d82d8a6fb959155291fe9312a51` | `d9143304d156814ae62bba74fcf5b4a3b8263ea9cea3fa7411e289287ebd1225` |
| qa/screenshots/step-keyboard-moves-the-threshold.png | `0d57be358bd182a61f18b1652e437cc14102c09d6a74fcd56f8628ebc506a479` | `a5a4950fc1b0c74fffea4e9540f2cab18dcb5df333f11deb2a74d3a2b587aaea` |
| qa/screenshots/step-open-how-the-bench-works.png | `266eaf5ca3e4ab95000d777acfeaf9ac8128e5dd30575e16ba9bd67305f27c61` | `9e101fdf5263dbc7592fb072227cdfb1ce6909aa61510ed6684dbb92694cd4f5` |
| qa/screenshots/step-open-the-claim-list.png | `172060abe8334d5ca0a3d484b2ae75d6cff16878c8de75cf51153e3032994b00` | `c80d246e6979f6ec7a42f6b2e713fa0b3a6c7e54ee0f02e4d5bac48c9b0a83b6` |
| qa/screenshots/step-switch-to-dark.png | `b1d2b791d26e4fd182812f52ae48754354f5692bf4e05a5a554c61ed993101aa` | `ff1de8715ea6a5a877e1f98e453ae620f63f1c3426683b64a0612933d1d95d87` |
| qa/screenshots/tablet-text-200.png | `ffcbb700aa591f372c7773729f82b3f3adb29df09612fc163bbbbcc576ba7405` | `c3d3a1d160687c770d646a590e84546fd18ddbb251aa22c435891b1b778289fe` |
| results/amendment-4-rerun-validation.public.json | `452518a92699d9587c95f6851135e7ea8f71cf8eb81a1125c444635d6d593ba1` | `c95f06ec568b505309a5642263661f9a7af6c88f8c39b349baf386c45c5ebdb0` |
| results/amendment-4-validation.public.json | `521752ffbd637f8b4c808897f827c7765626615dda97c541e60a9b66708b6afa` | `7b8d8aa520cd96a3742c0ac95d0bbae10d6a59dc1eb04d5f60f8b1855d9c77ff` |
| results/extension-run.json | `a6723224b54a6fe09a254c56792199f17710922e0a2b909e38886430b231666a` | `fbfb4f40c3ab661390e14c1583dfcb6da487c17f8c2eb822a19ff70e4feaba6f` |
| results/extension-run.v1.json | `d68a5e9bf23dd18730767941a65b9da43e8f6c4e43cdccc76006766534da8c51` | `4739001e8c631ccda12b95066294c5a8225a12b8c7de67fb04024bc007b35800` |
| results/extension-run.v2.json | `93e2d30e88d6b59ebddcdfa027ca8308f6460af811ff2f7cc81706e9748d1749` | `c5cb6cfe99b9bbb54dd1c8ae81e8bee4b82d8cc7cdb94e72a7622c3d8bdc347e` |
| results/extension-run.v3.json | `f290002c7df406f1af0e0aa19cc2589d3b191337e9bfa8f0a50fc61046fed8f2` | `5b90fddb70f401cbc2d2fa423f02d9792973d218b3f644222d875f6373118799` |
| results/logs/a3-rerun-venv-build.log | `d1258bfb1eb009bda6190f160f2e4496b24af9c57d65a72bdb8ec2d4370a974d` | `03553470b300091443f7347dffec0991abfe6d2664f54a7c7ce9bdd7a4cbfec8` |
| results/logs/a4-rerun-venv-build.log | `e8ad1bef7921f5ed1c13754af5900615d7b07a80003379d23acdb3c324b7e4c9` | `7d6a278a6920bb9814de81f3f4621873435e726577badbfe41269708536ef9d1` |
| results/logs/amendment-rerun-venv-build.log | `061cc0574bbf3b511a67a41a105faf4b0fc0a141c89542f3743e8e66db3aa22a` | `5a1fb97bd2687fbc8fb113fe22f16cf98b2722adff7536d6a6409c1d98315c23` |
| results/logs/rerun-steps.json | `6c4991b1bd76e2bdac623d5f839a470b28420f4a8d874b2815866876c896231a` | `cadef078c6a6c65fb46448e1a556da2a4535e796fc6c2a6ddd7348cc9933e44e` |
| results/main-independent-validation.json | `bd24288790df6f1010048cf64a0c9c16c51d30c9abfbc8a200e0f68ac88f98d4` | `3f4068c8676d90df7bd4cd309df67a21f39a0ce07ede68e870d9b9f6f27272ab` |
| results/main-validation.json | `3163596e1d5049fbc719d755cf08b41ee8a632161d1ffd34bf2d46e097834d2c` | `1a2c2c0203931e6a6c2127e9d87925fb5f94610506a6bf6662ff20be4b32ac7a` |
| results/rerun.v1.json | `ae9ed4cce5d0bc1fd8d9d796edca510e4a330bce436f6084c5b4de0d99aab977` | `c4e2d11ba47848150c5ba10bb1f318b12747e8bc57180cb4286e94717290d09f` |
| results/rerun2-validation.json | `6c2ac241ecff8c48efe20a54711e273d204e32e797fb01c00eb864d0ef4c0a95` | `f106ed6094db11c32eff9183d261cd80d5439ce75ec35081085a43789d2d56e1` |
| website/dist/data.json | `5519f64a4550a813131bdb10b940fa4640aff8f5a73d3b936c8419928f2b8dd6` | `88e5b3c518f39a77a21b45527e68d584b1d284d0a6defd14079d307a4e278f63` |
| website/public/data.json | `5519f64a4550a813131bdb10b940fa4640aff8f5a73d3b936c8419928f2b8dd6` | `88e5b3c518f39a77a21b45527e68d584b1d284d0a6defd14079d307a4e278f63` |

## Public validation-copy regeneration

The public-copy helper now reproduces both existing redactions: raw-output lists become counts and canonical hashes, and the opaque query identifier in one planted-corruption name is withheld. Regeneration from the supplied full records matches both released public files byte for byte. Their numerical results, Boolean outcomes and file bytes are unchanged.

## Website privacy wording

The evidence section now states that the download uses redacted publication copies. It previously said nothing needed redacting, which did not describe the documented publication changes. This wording correction changes no scientific values or validation records.

## Enlarged-text layout

The skip link now wraps within the viewport, and the static method grids shrink on narrow screens when text is enlarged. This repairs horizontal page overflow at 320px with 250% root text size. The change is limited to CSS and rebuilt asset references; scientific records, data and application JavaScript are unchanged.

## Playback and motion preferences

Enabling reduced motion during threshold playback now pauses the timer at the current threshold. Previously the playback control became hidden while the timer continued advancing. Restoring the preference leaves playback paused until started again. Scientific data and recorded outcomes are unchanged.

## Website wording

Section headings and tool instructions now use shorter, more direct wording. The loading error explains which saved file the page needs. Study values, limitations, citations, controls and exported records are unchanged.
