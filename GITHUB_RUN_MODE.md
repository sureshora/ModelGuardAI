# Run ModelGuardAI on GitHub

ModelGuardAI has two independent GitHub run modes. Neither requires AI API keys,
a paid AI API subscription, or a running VPS. This is a public repository:
**GitHub Actions artifacts contain public-source evidence and are not a place for
private model registries, API keys or customer data.** Keep the Codespaces preview
port private.

## 1. GitHub Actions: manually run the monitor

1. Open [Public lifecycle monitor](https://github.com/sureshora/ModelGuardAI/actions/workflows/lifecycle-monitor.yml).
2. Select **Run workflow**, choose the default branch (main), and click **Run workflow**.
3. Open the run and inspect its **Summary**, which reports parsed sources,
   retrieval errors, evidence coverage, and the outcome.
4. Download the artifact named **modelguard-lifecycle** containing:
   - `public_models.db` — cumulative SQLite master and source/evidence history;
   - `lifecycle_report.json` — current run's evidence and source checks;
   - `lifecycle_report.csv` — current run's model evidence rows.

The workflow runs once when its own workflow configuration is changed on the default branch, and daily at **12:17 UTC** (7:17 AM EST / 8:17 AM EDT in
Boston), subject to GitHub scheduling delays and repository Actions settings.
It uses a standard Ubuntu runner, with a 35-minute timeout and no provider keys.
Only the default branch publishes artifacts. There are no automatic commits to
the main branch or writes to your VPS. The monitor restores the latest unexpired
successful run's verified SQLite database before scanning; it starts fresh if
no retained snapshot exists. Artifacts are retained for 30 days (subject to
repository limits). Download a backup if you need long-term history. A long
period of inactivity or disabled Actions can interrupt scheduled runs.

Scanner outcomes are not software test failures:

| Scanner exit | Interpretation |
|---|---|
| 0 | Completed without a reported lifecycle risk or incomplete evidence |
| 1 | Review lifecycle evidence: scheduled, deprecated, retired or redirected |
| 2 | Partial / unverified evidence (or a fatal scanner error) |

The workflow verifies SQLite, the report and the CSV before publishing; a fatal
execution or missing/mismatched output fails the workflow. Partial retrieval
and extraction outcomes are visible in the Summary and logs. No evidence or a
failed retrieval does not establish retirement. A green workflow means the
monitoring batch and its outputs were saved, not that every model is active.

## 2. GitHub Codespaces: live backend and frontend

1. Open [ModelGuardAI](https://github.com/sureshora/ModelGuardAI).
2. Click **Code → Codespaces → Create codespace on main**. Choose a **2-core**
   machine if available to conserve your allowance.
3. Wait for the dev container setup to finish. It installs Python 3.12
   dependencies into `.venv`, installs Node.js 22 dependencies, and runs the
   production Next.js build.
4. In the Codespaces terminal, fetch the latest retained monitoring snapshot:

   ```bash
   bash scripts/restore-monitor.sh
   ```

   If no artifact has been generated, run the public monitor directly:

   ```bash
   .venv/bin/python lifecycle.py --discover --validate-sources --csv lifecycle_report.csv
   ```

   Source errors can produce exit 2 while still saving useful partial results.
   Existing local databases are never overwritten by the restore command. To
   replace the local master deliberately, stop the dashboard, back up/rename the
   current database, and rerun the restore script. The script does not restore
   the JSON/CSV outputs because those can be downloaded directly from Actions.

5. Start the application:

   ```bash
   bash scripts/run-dashboard.sh
   ```

6. In the **Ports** tab, select port **8080** and open its forwarded URL. Confirm
   the port visibility is **Private**. The same FastAPI process serves the
   production frontend and `/api/health`, `/api/summary`, and all other read APIs.
   Keep the port private and do not share the database or forwarded URL with
   unauthorized people.

The dashboard's Settings page links to the Actions workflow. Scan controls are
intentionally disabled on forwarded Codespaces; scan from the terminal or
Actions instead. After running the CLI, click Refresh. Actions and Codespaces
use separate databases; a completed Actions run does not automatically change
a live Codespaces database. A new public snapshot can be restored as above.
Run one database writer at a time.

If you rebuild the container or setup did not finish, run:

```bash
bash scripts/setup-codespace.sh
```

Then restart the dashboard. Stop it with Ctrl+C; use GitHub's Codespaces page
to stop the whole codespace when you finish. Stopping saves compute time;
deleting unused spaces also removes their stored files, so back up your work.

## 3. Cost control

- Public repository, standard GitHub-hosted Actions runner: generally free
  subject to GitHub's usage policies and limits.
- Codespaces: personal accounts may have an included compute/storage allowance.
  A 2-core machine uses two core-hours per clock hour; stopping it avoids
  unnecessary compute. Storage can continue counting when stopped.
- Review [billing and usage](https://github.com/settings/billing) and set a
  stopping budget before creating a codespace. Do not make a forwarded port
  public, enable larger or paid runners, or add API keys.

These run modes are for monitoring, testing and preview; Codespaces stops when
idle and GitHub Actions is a batch runner. Your existing production VPS
deployment remains independent and should retain Nginx HTTPS and access control.

## 4. Verification

```bash
.venv/bin/python -m unittest discover -s tests -v
npm --prefix frontend run build
.venv/bin/python -m scripts.smoke_dashboard
```

The Tests workflow checks the existing cross-platform CLI matrix and runs the
dashboard API tests, production build and same-origin smoke test on Linux.
