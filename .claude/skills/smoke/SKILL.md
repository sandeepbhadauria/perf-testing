# Skill: Smoke Test

Run an end-to-end smoke test of the Locust web UI using Playwright.

## Steps

Execute the following steps in order. If any step fails, stop, capture a screenshot, report the failure with the screenshot path, and suggest a fix. If all steps pass, report success with a summary.

### 1. Ensure Locust is running

Check if Locust is already listening on port 8089:

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8089/locust/ || true
```

If NOT running (non-200 response), start it in the background:

```bash
.venv/bin/python -m locust -f examples/basic.py --web-port 8089 &
LOCUST_PID=$!
```

Wait up to 10 seconds for it to become ready:

```bash
for i in $(seq 1 10); do
  if curl -s -o /dev/null -w "%{http_code}" http://localhost:8089/locust/ | grep -q 200; then
    break
  fi
  sleep 1
done
```

### 2. Navigate to the Web UI

Use Playwright MCP tools to:

- Navigate to `http://localhost:8089/locust/`
- Wait for the page to load (look for the Locust swarm form or start button)
- Take a snapshot to confirm the UI rendered

The base path is `/locust/` — the UI does NOT serve at the server root `/`.

### 3. Start a test with 10 users

- Find the "Number of users" input field and fill it with `10`
- Find the "Ramp up" (users per second) input field and fill it with `10`
- Find the "Host" input field and fill it with `http://localhost:8089` (target itself for a safe smoke test)
- Click the Start button to begin the swarm

### 4. Verify dashboard renders with live stats

- Wait 3-5 seconds for stats to accumulate
- Verify the stats table is visible (look for elements containing request counts or RPS)
- Confirm at least one row of stats data appears (non-zero request count)
- Take a screenshot of the running dashboard

### 5. Stop the test

- Click the Stop button to end the swarm
- Verify the UI returns to the stopped state

### 6. Report results

**On success:**
```
Smoke test PASSED.
- Locust UI loaded at http://localhost:8089/locust/
- Swarm started with 10 users
- Dashboard rendered live stats (confirmed non-zero request counts)
- Screenshot: <path>
```

**On failure:**
```
Smoke test FAILED at step <N>: <step name>
- Error: <what went wrong>
- Screenshot: <path>
- Suggested fix: <actionable suggestion>
```

### 7. Cleanup

If Locust was started by this skill (not pre-existing), kill it:

```bash
kill $LOCUST_PID 2>/dev/null || true
```

## Notes

- The Playwright MCP tools are: `mcp__playwright__browser_navigate`, `mcp__playwright__browser_snapshot`, `mcp__playwright__browser_fill_form`, `mcp__playwright__browser_click`, `mcp__playwright__browser_find`, `mcp__playwright__browser_take_screenshot`, `mcp__playwright__browser_wait_for`
- Always use `mcp__playwright__browser_snapshot` after navigation to understand page structure before interacting
- If Playwright tools are unavailable, report that the MCP server is not connected and skip browser steps
- Screenshots should be saved to the project root with a descriptive name like `smoke-test-result.png`
