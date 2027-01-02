# CHANGELOG

<!-- version list -->

## v0.10.1 (2027-01-02)

### Bug Fixes

- Handle malformed media dates and document NAS workflow
  ([#16](https://github.com/Sousa99/album-manager-cli/pull/16),
  [`2ea04c0`](https://github.com/Sousa99/album-manager-cli/commit/2ea04c0e2580bec7b71cf8a2d401198dfcca47d9))


## v0.10.0 (2027-01-02)

### Features

- Add group dry-run date report ([#15](https://github.com/Sousa99/album-manager-cli/pull/15),
  [`0084d54`](https://github.com/Sousa99/album-manager-cli/commit/0084d5442374d163ce711d46444f2ba79aa32f09))


## v0.9.1 (2027-01-02)

### Bug Fixes

- Place undated assets flat in UNKNOWN root
  ([#14](https://github.com/Sousa99/album-manager-cli/pull/14),
  [`237241f`](https://github.com/Sousa99/album-manager-cli/commit/237241f25a9ce3540137022af364326201ce82a9))


## v0.9.0 (2027-01-02)

### Chores

- Restrict NAS updater pruning to version directories
  ([#12](https://github.com/Sousa99/album-manager-cli/pull/12),
  [`18413de`](https://github.com/Sousa99/album-manager-cli/commit/18413de6074da7a7b8c5e10cb7de103ee03cc2c0))

### Features

- Add safe migration tooling for archive runs
  ([#13](https://github.com/Sousa99/album-manager-cli/pull/13),
  [`46d8ee5`](https://github.com/Sousa99/album-manager-cli/commit/46d8ee5aa3a8515e99b73854d8e35ba495e5cdb0))


## v0.8.2 (2027-01-01)

### Bug Fixes

- Handle checksum filenames with ./ prefix
  ([#11](https://github.com/Sousa99/album-manager-cli/pull/11),
  [`edf5783`](https://github.com/Sousa99/album-manager-cli/commit/edf57831a70067f745ac7833e2ce3066819859c5))

### Chores

- **deps**: Bump pillow from 11.2.1 to 13.0.0
  ([#5](https://github.com/Sousa99/album-manager-cli/pull/5),
  [`9fdb172`](https://github.com/Sousa99/album-manager-cli/commit/9fdb172a3d0b756f72bbdafc11759d2cc111d521))


## v0.8.1 (2027-01-01)

### Bug Fixes

- Keep release version lockfile and changelog in sync
  ([#8](https://github.com/Sousa99/album-manager-cli/pull/8),
  [`756bc2a`](https://github.com/Sousa99/album-manager-cli/commit/756bc2adebe6f59c0096e7af97a16f7728f30fef))

- Push release commits over deploy-key SSH
  ([#10](https://github.com/Sousa99/album-manager-cli/pull/10),
  [`b403d48`](https://github.com/Sousa99/album-manager-cli/commit/b403d48405f11bc80a9ebeebdee724675c650372))

- Use release deploy key with inherited secrets
  ([#9](https://github.com/Sousa99/album-manager-cli/pull/9),
  [`0759903`](https://github.com/Sousa99/album-manager-cli/commit/0759903ff4cb90d284dc14775e5bc8eeee4f78a5))

### Chores

- Make NAS updater independent of working directory
  ([`0378ec9`](https://github.com/Sousa99/album-manager-cli/commit/0378ec9a4a03e8df667d4706851a4f18eed59527))

- Prepare semantic-release v10 changelog updates
  ([#7](https://github.com/Sousa99/album-manager-cli/pull/7),
  [`01aba40`](https://github.com/Sousa99/album-manager-cli/commit/01aba40bfc1a2433a24381cfbcdeed427d9f10c7))

- **deps**: Bump opencv-python from 4.11.0.86 to 5.1.0.95
  ([#3](https://github.com/Sousa99/album-manager-cli/pull/3),
  [`dd07b29`](https://github.com/Sousa99/album-manager-cli/commit/dd07b29d69749e5ef115743925a66de0a61d6a9b))

- **deps**: Bump the github-actions group with 6 updates
  ([#1](https://github.com/Sousa99/album-manager-cli/pull/1),
  [`8ee127b`](https://github.com/Sousa99/album-manager-cli/commit/8ee127b635010c19991166ec0b289f639146245b))

- **deps**: Bump the minor-and-patch group across 1 directory with 2 updates
  ([#2](https://github.com/Sousa99/album-manager-cli/pull/2),
  [`0c2cd87`](https://github.com/Sousa99/album-manager-cli/commit/0c2cd875352a2968adabc27d8b13f35db5e060fe))

- **deps-dev**: Bump python-semantic-release from 9.21.2 to 10.7.0
  ([#4](https://github.com/Sousa99/album-manager-cli/pull/4),
  [`cf9a96d`](https://github.com/Sousa99/album-manager-cli/commit/cf9a96d6e49b698d3ca79ff9859a815d31a24b5a))

### Continuous Integration

- Fix Dependabot metadata output expression
  ([`1671ad7`](https://github.com/Sousa99/album-manager-cli/commit/1671ad78b2d4504e660244805a80f28a52828a2c))

- Run Dependabot auto-merge on pull_request
  ([#6](https://github.com/Sousa99/album-manager-cli/pull/6),
  [`8c17b1f`](https://github.com/Sousa99/album-manager-cli/commit/8c17b1fb025c24b40a9a4e158ffa6fb9190eba67))


## v0.8.0 (2027-01-01)

### Chores

- Switch to uv and standardize quality tooling
  ([`4f5ad59`](https://github.com/Sousa99/album-manager-cli/commit/4f5ad59c0e32b82010904127ba3591662bd48095))

### Continuous Integration

- Add PR checks, Dependabot and pre-commit hooks
  ([`692b108`](https://github.com/Sousa99/album-manager-cli/commit/692b108ad7e7d0bb76a1750e23586c37afea0173))

- Auto-merge non-major Dependabot updates
  ([`eaa5939`](https://github.com/Sousa99/album-manager-cli/commit/eaa593940627c1720c27b0689e5696a5b843753f))

- Pin setup-uv action tag
  ([`f82822b`](https://github.com/Sousa99/album-manager-cli/commit/f82822b0103b2c60497de250b845dcad784eadc4))

### Documentation

- Improve GitHub documentation and release automation
  ([`6fd5286`](https://github.com/Sousa99/album-manager-cli/commit/6fd5286b093ea64a2e7bfdca1f856ad409637c22))

### Features

- Add NAS release updater and checksums
  ([`6f2a8a9`](https://github.com/Sousa99/album-manager-cli/commit/6f2a8a97cb30e3f8a8e26ecfede1bf16a9f475d7))

- Add persistent ledger and year-based organization
  ([`0f8aa1b`](https://github.com/Sousa99/album-manager-cli/commit/0f8aa1bf21c9412500fdb33a4c130c0a7606bf83))

### Refactoring

- Share logging, progress stats and analysis summary
  ([`7a6f82b`](https://github.com/Sousa99/album-manager-cli/commit/7a6f82bc429e02a7a7d1884feab9c32f2a2fe6cb))


## v0.7.1 (2025-09-15)

### Bug Fixes

- Use correct version for ledger
  ([`ab17ae0`](https://github.com/Sousa99/album-manager-cli/commit/ab17ae0aa6d89f967ed76193730185201bf25c39))


## v0.7.0 (2025-09-15)

### Features

- Standardizartion of file versioning for no conflicts
  ([`47a96fe`](https://github.com/Sousa99/album-manager-cli/commit/47a96fe0a78e65a3bb28c4f0b15a69ea86259283))


## v0.6.1 (2025-08-25)

### Bug Fixes

- Typehints wrongly used
  ([`078f07c`](https://github.com/Sousa99/album-manager-cli/commit/078f07c943f9007cbe998ce5b9d0dda96472273a))


## v0.6.0 (2025-08-25)


## v0.5.1 (2025-08-18)

### Bug Fixes

- Only report conflicting files with different content
  ([`6565e81`](https://github.com/Sousa99/album-manager-cli/commit/6565e813c315262414d06b31fad083608110f44c))

### Features

- Manifest report conflicts and repeats
  ([`28c734c`](https://github.com/Sousa99/album-manager-cli/commit/28c734cc9088a49b4c87cc47278a89b65f501072))


## v0.5.0 (2025-08-18)

### Features

- Report failure on overwriting asset and deal with repeated asset names in default album
  ([`3c31bb2`](https://github.com/Sousa99/album-manager-cli/commit/3c31bb2b2d07a0bc2b35656a9089e5c4d5f897b4))


## v0.4.1 (2025-07-12)

### Bug Fixes

- Experiment by switching to copy2 utility
  ([`b0f6892`](https://github.com/Sousa99/album-manager-cli/commit/b0f68923081d90344ea1b00d5cdcb57f2af373d8))


## v0.4.0 (2025-07-09)

### Documentation

- Update documentation to match scripts developed
  ([`59669a5`](https://github.com/Sousa99/album-manager-cli/commit/59669a577d10442a146e894c451c422b6b89d29e))

### Features

- Manifest filename includes timestamp
  ([`b33139a`](https://github.com/Sousa99/album-manager-cli/commit/b33139a59ad1240a1ad3b7b1b47b9a4ea17eb14f))


## v0.3.0 (2025-07-08)

### Features

- Develop script to analyze manifest files
  ([`f536246`](https://github.com/Sousa99/album-manager-cli/commit/f53624677ed7fcd0589c4e92d6c12cd2e4babf02))


## v0.2.0 (2025-07-08)

### Chores

- Add necessary stubs for tqdm
  ([`5eb4bd3`](https://github.com/Sousa99/album-manager-cli/commit/5eb4bd38b096260ca8759c1dc659182c810bd3f9))

- Remove unused scripts
  ([`277d79b`](https://github.com/Sousa99/album-manager-cli/commit/277d79bd91d0f47d8264217d8531f3b633688eb5))

- Update requirements.txt
  ([`2ce9561`](https://github.com/Sousa99/album-manager-cli/commit/2ce9561ff272efbc7eb1dd1c02a76c0e3bd8cc16))

### Continuous Integration

- Remove unused dependency
  ([`f7163e2`](https://github.com/Sousa99/album-manager-cli/commit/f7163e2c76cd99240bf91bc679ec56d231dc4cce))

### Features

- Add tqdm for progress bars on script execution
  ([`8dc9114`](https://github.com/Sousa99/album-manager-cli/commit/8dc9114c6391217d55871488d66824e9deed7115))

- Export manifest.json at end
  ([`32b25dd`](https://github.com/Sousa99/album-manager-cli/commit/32b25dd1dc08ff1d8228de66540c40bd9999055a))


## v0.1.0 (2025-05-19)

### Bug Fixes

- Final fixes for edge cases
  ([`5b9fdb5`](https://github.com/Sousa99/album-manager-cli/commit/5b9fdb590be556ea6106fbf40c106400a348b7b5))

- Handle edge-cases encountered while parsing actual assets
  ([`c03094c`](https://github.com/Sousa99/album-manager-cli/commit/c03094c7dfba92fc7e487ce30e3c86f5db0e93d9))

- Separate scripts with graphical requirements from non-graphical
  ([`66a25bd`](https://github.com/Sousa99/album-manager-cli/commit/66a25bd067b4a88c21a0a1d71040f21f9a668e79))

- Support heic and heif extension images
  ([`2661d61`](https://github.com/Sousa99/album-manager-cli/commit/2661d61c711c70265b759845728c818c6727461d))

### Chores

- Remove unnecessary typehints
  ([`5b991e1`](https://github.com/Sousa99/album-manager-cli/commit/5b991e1df4cc60190ccd41c4269ec2fbf73062d5))

- Rename script
  ([`c5b451d`](https://github.com/Sousa99/album-manager-cli/commit/c5b451d06da6583031be5a38e7a8947382473e8f))

- Update dependencies
  ([`8c3c17c`](https://github.com/Sousa99/album-manager-cli/commit/8c3c17c25b29571bd39946755b56b9c428fdad05))

### Code Style

- Format code and typing fixes
  ([`6e866bd`](https://github.com/Sousa99/album-manager-cli/commit/6e866bd68aad45aa3032b0732cb4b1e4c921a246))

- Format code and typing fixes
  ([`a7b6c19`](https://github.com/Sousa99/album-manager-cli/commit/a7b6c190618c2e1c02ffb7586b1147cdfa2e65cf))

- Format code and typing fixes
  ([`49b53b8`](https://github.com/Sousa99/album-manager-cli/commit/49b53b80f810f6e64740e8bbfb7e1fe57f456c04))

### Continuous Integration

- Add basic code quality validation
  ([`14f5aa2`](https://github.com/Sousa99/album-manager-cli/commit/14f5aa2674f7f3a29252673af5e90364be1430f8))

- Add code quality dependencies
  ([`290bc01`](https://github.com/Sousa99/album-manager-cli/commit/290bc0149c24bf42bc2b2df54a0af410b4a704b0))

- Add ruff to gitignore
  ([`1ef90e6`](https://github.com/Sousa99/album-manager-cli/commit/1ef90e6aa613e4254c25e60de80da88b7f6ecb9e))

- Attempt install specific python version
  ([`35e1b0c`](https://github.com/Sousa99/album-manager-cli/commit/35e1b0c72813314fb142e31e6e2ecd3b3d5825ad))

- Create bogus test to pass workflow
  ([`43b7a7a`](https://github.com/Sousa99/album-manager-cli/commit/43b7a7a56c7dddda4c1b749dd3d9cbcd1c48addf))

- Create dependency between code quality and release jobs
  ([`b8d9fac`](https://github.com/Sousa99/album-manager-cli/commit/b8d9fac42b52276ba7fe9846e30bb6c550722644))

- Experiment across jobs
  ([`bc83c6c`](https://github.com/Sousa99/album-manager-cli/commit/bc83c6ce33fdf3c797b02fd74f31e55ab535975b))

- Fix basic problems with workflow
  ([`d72e736`](https://github.com/Sousa99/album-manager-cli/commit/d72e7363d3a86f67acbab11043165737383d101b))

- Freeze dependencies
  ([`5ccde49`](https://github.com/Sousa99/album-manager-cli/commit/5ccde49eaaf62620ef16e38f22adde61b37db9ff))

- Generate requirements.txt file from poetry
  ([`f7b29df`](https://github.com/Sousa99/album-manager-cli/commit/f7b29dfe866973335108fc95b397d5fc9aa08241))

- Install correct version of python
  ([`3a58759`](https://github.com/Sousa99/album-manager-cli/commit/3a587597419927f0793a2a56ef845c75259ec52b))

- Pipeline for publishing project
  ([`6635280`](https://github.com/Sousa99/album-manager-cli/commit/66352801796db8845a5707e7c2115a4b68185f5f))

- Release needs special permissions
  ([`60a04e0`](https://github.com/Sousa99/album-manager-cli/commit/60a04e0d30bc18c0d80051c4089b904e13131a9a))

- Release needs special permissions
  ([`f564878`](https://github.com/Sousa99/album-manager-cli/commit/f564878483045c6a0a4be14fafde53c82e6726ad))

- Release needs to check out history
  ([`463f2b4`](https://github.com/Sousa99/album-manager-cli/commit/463f2b413d50a29765cabdfaf4dc27928998c67e))

- Resolve mypy problems
  ([`6ea9f19`](https://github.com/Sousa99/album-manager-cli/commit/6ea9f19f58990dc3d9891751d447c9cdd5638aa5))

- Solve ruff problems
  ([`a6b61bf`](https://github.com/Sousa99/album-manager-cli/commit/a6b61bfff5e19200bbe3042510d44da8bd3b6316))

- Update poetry project for complete build
  ([`629cd41`](https://github.com/Sousa99/album-manager-cli/commit/629cd418d304d8f43b4788daf08de3a8f6decb81))

### Documentation

- Add basic README for project
  ([`17eaef6`](https://github.com/Sousa99/album-manager-cli/commit/17eaef68c675542a747d3b166bab2f4c057519a2))

- Update requirements.txt
  ([`230ddcb`](https://github.com/Sousa99/album-manager-cli/commit/230ddcba405bd55c18919b47c98add1d8b9483bd))

### Features

- Add support for video processing
  ([`6490160`](https://github.com/Sousa99/album-manager-cli/commit/64901606b26281f1f04d6fcb2c1dd206e580feef))

- Basic album generation by grouping photos
  ([`c6ecc63`](https://github.com/Sousa99/album-manager-cli/commit/c6ecc63a7aa6ebbd717966be95485b3c67c3f872))

- Basic project definition
  ([`0784824`](https://github.com/Sousa99/album-manager-cli/commit/078482434f45ad5bcb5df9dfa8ea97959c9e67a7))

- Downgrade to python 3.8
  ([`90dc599`](https://github.com/Sousa99/album-manager-cli/commit/90dc59925ac805b137db461baee302af0475752f))

- Generate entrypoint script to group photos non-interactively
  ([`d72ef93`](https://github.com/Sousa99/album-manager-cli/commit/d72ef93df154d236f054c09a9b4631830d400c07))

- Update dependencies
  ([`d3b5a75`](https://github.com/Sousa99/album-manager-cli/commit/d3b5a75bee97d30c70cf5480eb44ea6e15c7d651))

- Update python version to 3.13
  ([`96c6ac2`](https://github.com/Sousa99/album-manager-cli/commit/96c6ac2b0ccc1dec589f705c6bc661ca0c1a2907))
