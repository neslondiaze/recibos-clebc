# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth.spec.ts >> Authentication Flows >> Login Flow >> should show validation errors for empty fields
- Location: tests/e2e/auth.spec.ts:41:5

# Error details

```
Error: browserType.launch: Failed to launch the browser process.
Browser logs:

<launching> /usr/bin/firefox -no-remote -headless -profile /tmp/playwright_firefoxdev_profile-BYDn6C -juggler-pipe -headless -silent
<launched> pid=11369
[pid=11369][err] *** You are running in headless mode.
[pid=11369][err] Gtk-Message: 09:16:35.185: Not loading module "atk-bridge": The functionality is provided by GTK natively. Please try to not load it.
[pid=11369][err] Could not find profile folder.
[pid=11369] <process did exit: exitCode=1, signal=null>
[pid=11369] starting temporary directories cleanup
Call log:
  - <launching> /usr/bin/firefox -no-remote -headless -profile /tmp/playwright_firefoxdev_profile-BYDn6C -juggler-pipe -headless -silent
  - <launched> pid=11369
  - [pid=11369][err] *** You are running in headless mode.
  - [pid=11369][err] Gtk-Message: 09:16:35.185: Not loading module "atk-bridge": The functionality is provided by GTK natively. Please try to not load it.
  - [pid=11369][err] Could not find profile folder.
  - [pid=11369] <process did exit: exitCode=1, signal=null>
  - [pid=11369] starting temporary directories cleanup
  - [pid=11369] <gracefully close start>
  - [pid=11369] <kill>
  - [pid=11369] <skipped force kill spawnedProcess.killed=false processClosed=true>
  - [pid=11369] finished temporary directories cleanup
  - [pid=11369] <gracefully close end>

```