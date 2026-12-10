# Brownfield adoption walkthrough (synthetic sample)

`product/` holds **Stockroom**, an invented existing product with source, tests, CI, product
docs, a product-owned `AGENTS.md` and `.gitignore`. Use it to rehearse
[`workflows/adopt.md`](../../workflows/adopt.md) without touching a real repository. It is test
data: it describes no real product, and any decision made while rehearsing is a synthetic
walkthrough decision, not a human approval of another project.

Run these PowerShell steps from the framework repository root. They create a unique temporary
folder **outside** the framework repository and outside any existing SDLC project.

1. Copy the product and commit it as the existing code:

   ```powershell
   $framework = (Get-Location).Path
   $tmp = Join-Path $env:TEMP ("brownfield-adopt-" + [guid]::NewGuid().ToString("N"))
   New-Item -ItemType Directory -Path $tmp | Out-Null
   Copy-Item -Recurse -Force (Join-Path $framework 'sdlc\samples\brownfield\product') $tmp
   $product = Join-Path $tmp 'product'
   Set-Location $product
   git init
   git add -A
   git -c user.name="SDLC Sample" -c user.email="sdlc-sample@example.invalid" commit -m "Existing Stockroom code"
   ```

2. Preview adoption. The dry run must report `merged AGENTS.md`, list every add or collision and
   write nothing (`git status --porcelain` stays empty):

   ```powershell
   python (Join-Path $framework 'sdlc\tools\install.py') $product --adopt --dry-run
   git status --porcelain
   ```

3. Adopt. Product files stay byte-identical; `AGENTS.md` and `.gitignore` keep their original
   content and gain only the framework section or ignore lines:

   ```powershell
   python (Join-Path $framework 'sdlc\tools\install.py') $product --adopt --name "Stockroom"
   git diff --stat
   ```

4. The installer's `--name` option initializes the tracker as part of adoption. Check routing:
   `status` must show `Mode    : brownfield` and point to `adopt.md`:

   ```powershell
   python (Join-Path $framework 'sdlc\tools\sdlc.py') --root $product status
   ```

5. Follow `adopt.md`: write `docs/architecture/current-state.md` with cited paths (for example
   `pyproject.toml`, `src/stockroom/inventory.py`, `tests/test_inventory.py`,
   `.github/workflows/ci.yml`), keep `python -m unittest discover -s tests` **proposed** until it
   is authorized and run, review the report, draft product instructions from accepted evidence,
   and register only owner-confirmed capabilities.

6. Commit the adoption artifacts so the worktree is clean, then request G1. The gate request must
   record the commit SHA as `existing_code_commit`; a dirty worktree must be refused. Stop at the
   pending G1 — approval remains a human decision for a real project.

7. Remove only the generated temporary folder when finished:

   ```powershell
   Set-Location $framework
   Remove-Item -Recurse -LiteralPath $tmp
   ```
