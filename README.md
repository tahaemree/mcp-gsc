# GSC Read Only

[Kurulum ve kullanım rehberi Türkçe](README.tr.md) · [Security model](SECURITY.md) · [Changes](CHANGELOG.md)

A local Google Search Console MCP server for prioritizing SEO work across selected properties. Independent fork of [AminForou/mcp-gsc](https://github.com/AminForou/mcp-gsc/tree/c14acf58e8e6cf7b825995ede92f95533864e50c), based on 0.6.0. This is a community project. The original MIT license is preserved.

**1.0.0 is a breaking release.** Stdio only, exact property allowlist, read-only Google scope. No site or sitemap mutations, HTTP server, tool-triggered login, raw credentials in environment variables or automatic token migration. Original PyPI commands install upstream.

## Start on Windows

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git. Enable the [Search Console API](https://console.cloud.google.com/apis/library/searchconsole.googleapis.com) in your own project. Configure consent, add your test user if applicable and download a **Desktop app** OAuth client JSON from [Google Auth Platform](https://console.cloud.google.com/auth/clients). Keep it outside your checkout, in a folder accessible only to your account.

```powershell
git clone --branch v1.0.0 https://github.com/tahaemree/mcp-gsc.git
Set-Location mcp-gsc
uv sync --locked --no-dev --no-editable
.\.venv\Scripts\gsc-readonly.exe login --profile seo --client "C:\Private\client.json"
(Resolve-Path .\.venv\Scripts\gsc-readonly.exe).Path
```

On Linux or macOS use `./.venv/bin/gsc-readonly` and an absolute client path. Login opens a browser from your terminal and waits on 127.0.0.1 for up to three minutes. Check the account and grant only Search Console read access. The OS vault stores the client credentials and refresh token. Remove the downloaded JSON from shared or synced folders.

Replace the example executable and properties in the MCP client configuration. Windows accepts forward slashes in JSON. Restart the client.

```json
{
  "mcpServers": {
    "gsc-readonly": {
      "command": "C:/Tools/mcp-gsc/.venv/Scripts/gsc-readonly.exe",
      "env": {
        "GSC_PROFILE": "seo",
        "GSC_ALLOWED_SITES": "sc-domain:example.com,https://example.org/blog/",
        "GSC_DATA_STATE": "final"
      }
    }
  }
}
```

Use a separate profile and MCP process per client. Only one credential source per process. The optional Claude and Cursor plugin templates expect the installed executable on PATH and the same environment configured in the host. For predictable configuration use the absolute executable above.

| Setting | Meaning |
|---|---|
| `GSC_ALLOWED_SITES` | Required comma-separated exact property IDs, case and trailing slash included. An empty list denies access. Wildcards have no special meaning. |
| `GSC_PROFILE` | Named OS vault entry created by login. Use letters, numbers, dash or underscore. |
| `GSC_CREDENTIALS_PATH` | Alternative to a profile. Absolute path to a trusted Google service account key. Give the account restricted access only to approved properties. |
| `GSC_DATA_STATE` | `all` (default) includes recent partial data. `final` requests settled results on tools that support it. |

Call `get_capabilities` offline, then `list_properties` to verify Google access. Missing sites usually indicate an exact-name mismatch or missing Google permissions. For profile replacement, run login again and restart. To remove a local grant, run `gsc-readonly logout --profile seo`, restart all clients and [revoke Google access](https://myaccount.google.com/connections). Old upstream grants and token files require separate cleanup.

## Find the pages worth investigating

Ask your assistant to run `prioritize_pages(site_url="sc-domain:example.com", limit=5)`, explain each loss and compare the top page's queries using the returned dates. The tool uses two adjacent 28-day windows ending on the last verified complete day. If freshness cannot be established, it stops.

Example with illustrative data. A page falls from 100 clicks on 1,000 impressions to 40 on 1,100. At its previous 10% CTR it would have had 110 clicks. The 60-click decline consists of a 70-click CTR loss offset by a 10-click benefit from higher visibility. Check the query mix, position and device breakdown before editing the snippet.

The split uses the previous CTR for changes in impressions and current impressions for changes in CTR. A position decline of at least two places steers the next check towards ranking when CTR dominates. This is a diagnostic heuristic. [Google may return a subset of rows](https://developers.google.com/webmaster-tools/v1/searchanalytics/query). Only matched pages are ranked by lost clicks. The report counts unmatched pages and flags the 25,000-row cap. Results are observations, not causal estimates or a traffic forecast.

| Task | Tools |
|---|---|
| Setup and scope | `get_capabilities`, `list_properties`, `get_site_details` |
| Priorities | `prioritize_pages`, `diagnose_traffic_drop`, `compare_search_periods` |
| Search and AI | `get_search_analytics`, `get_advanced_search_analytics`, `get_search_by_page_query`, `get_performance_overview`, `get_ai_performance` |
| Indexing | `inspect_url_enhanced`, `batch_url_inspection`, `check_indexing_issues` |
| Sitemaps | `get_sitemaps`, `list_sitemaps_enhanced`, `get_sitemap_details` |

## Verify and update

```sh
uv sync --locked --no-editable
uv run --no-sync python -m unittest -q
uv run --no-sync python scripts/e2e_check.py
uv run --no-sync python scripts/audit_lock.py
```

The first two checks use fixtures and an unconfigured stdio subprocess. The audit sends only locked package names and versions to OSV. For an optional live check set the documented environment variables and run `uv run --no-sync python scripts/live_check.py`. It reads properties and prints only the permitted count.

After reviewing dependency changes, use `uv lock --upgrade`, then `uv export --locked --no-dev --no-emit-project --no-header -o requirements.txt`. Repeat the checks and review both files together. CI runs on pushes, pull requests and weekly. To use Docker mount a restricted service account file read-only at runtime, set the path and allowlist and use interactive stdin without a TTY or exposed port. The optional bundle script requires a trusted local mcpb CLI and a pre-existing vault profile.
