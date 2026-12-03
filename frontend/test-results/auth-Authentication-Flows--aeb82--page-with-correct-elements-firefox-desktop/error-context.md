# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth.spec.ts >> Authentication Flows >> Login Flow >> should display login page with correct elements
- Location: tests/e2e/auth.spec.ts:29:5

# Error details

```
Error: browserType.launch: Failed to launch the browser process.
Browser logs:

<launching> /usr/bin/firefox -no-remote -headless -profile /tmp/playwright_firefoxdev_profile-VeHIyX -juggler-pipe -headless -silent
<launched> pid=11360
[pid=11360][err] *** You are running in headless mode.
[pid=11360][err] Gtk-Message: 09:16:35.194: Not loading module "atk-bridge": The functionality is provided by GTK natively. Please try to not load it.
[pid=11360][err] Could not find profile folder.
[pid=11360] <process did exit: exitCode=1, signal=null>
[pid=11360] starting temporary directories cleanup
Call log:
  - <launching> /usr/bin/firefox -no-remote -headless -profile /tmp/playwright_firefoxdev_profile-VeHIyX -juggler-pipe -headless -silent
  - <launched> pid=11360
  - [pid=11360][err] *** You are running in headless mode.
  - [pid=11360][err] Gtk-Message: 09:16:35.194: Not loading module "atk-bridge": The functionality is provided by GTK natively. Please try to not load it.
  - [pid=11360][err] Could not find profile folder.
  - [pid=11360] <process did exit: exitCode=1, signal=null>
  - [pid=11360] starting temporary directories cleanup
  - [pid=11360] <gracefully close start>
  - [pid=11360] <kill>
  - [pid=11360] <skipped force kill spawnedProcess.killed=false processClosed=true>
  - [pid=11360] finished temporary directories cleanup
  - [pid=11360] <gracefully close end>

```