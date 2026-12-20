# How we work

1. Never push directly to `main`.
2. Each member works on their own branch:
   - `feature/simulator`
   - `feature/visualization`
   - `feature/ui`
   - `feature/integration`
3. Pull `main` often: `git pull origin main` then merge into your branch.
4. When a piece works and its tests pass, open a pull request into `main`.
   Someone else on the team reviews it before merge.
5. Everything is in English: code, identifiers, comments, commit messages, report.
6. Do not change `hexacopter/common/` alone. Those classes are the contract
   between all parts. Agree with the team first.
7. Add a test in `tests/` for what you write, and run `pytest -q` before pushing.
