# orchnes

npm distribution of **orchnes**, the [Orchnes 360](https://github.com/orchnesai/orchnes-360) command-line tool: validate Agent Skills, install them for supported targets, export them to nine formats, route tasks to model tiers and call supported OpenAI-compatible or Anthropic APIs through one gateway. Compatible local endpoints are supported; hosted providers may charge for inference.

```sh
npx orchnes --help
# or
npm install -g orchnes
```

The package contains a small launcher with no dependencies and no install script. On first run it downloads the prebuilt binary for your platform from the matching [GitHub Release](https://github.com/orchnesai/orchnes-cli/releases), checks its SHA-256 against the checksums shipped in this package, and caches it (`ORCHNES_CACHE_DIR` overrides the location). First launch requires network access to GitHub Releases. On later launches, the launcher verifies the cached binary again.

Prebuilt binaries: Linux x64/arm64 (static musl), macOS x64/arm64, Windows x64. Elsewhere, install with Rust: `cargo install orchnes --locked`.

Source, documentation and issues: https://github.com/orchnesai/orchnes-cli · MIT license.
