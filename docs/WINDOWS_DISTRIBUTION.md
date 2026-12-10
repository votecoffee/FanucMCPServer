# Windows desktop download

Download the Windows x64 executable or portable ZIP from
[GitHub Releases](https://github.com/votecoffee/FanucMCPServer/releases).
The ZIP also includes the MIT license, dependency notices and synthetic demo
backups. Extract it into a writable folder and double-click the executable.
Python and Qt are bundled. No Python installation is required.

The executable uses the existing application icon. Normal desktop settings and
robot profiles remain in the application's user configuration directory.
These portable builds are unsigned.

## Scope

The download provides the desktop workbench, file/backup workflows and offline
analysis. Native FANUC access requires a separately installed compatible,
licensed vendor provider. Native controller and deployment acceptance remain
separate from the saved-file checks used for this release.

For the MCP server and Codex plugin, follow
[the existing setup guide](ROBOT_PLUGIN_SETUP.md). Running the portable desktop
does not register an MCP plugin or change a chat client's configuration.

## Try the saved-file pipeline

Open `examples/demo/current` through **Workspace > Open backup/workspace**.
Inspect **Programs**, search `DI[12]` under **Search / Analysis**, follow the
dependency tree, then compare `examples/demo/baseline` with `current` on
**Compare / Restore**. The sample README explains the two changed programs.
These synthetic listings are not compiled or commissioned robot programs.

## Verify a download

Compare the downloaded file with the release's `SHA256SUMS.txt`:

```powershell
Get-FileHash -Algorithm SHA256 .\FanucMCPServer-<version>-windows-x64.exe
```

The executable also provides a bounded offline package check. It creates its own
settings and sample copies under the specified output directory, opens the real
GUI offscreen, exercises the sample pipeline and writes `verification.json` plus
an application capture. It does not connect to a controller.

```powershell
.\FanucMCPServer-<version>-windows-x64.exe --verify-package C:\Temp\FanucPackageCheck
```

## Build from source

Use 64-bit Windows and a supported 64-bit Python. Stamp the release once using
[release versioning](RELEASE_VERSIONING.md), then build in an isolated environment.
Do not restamp during the build.

```powershell
py -3.14 -m venv .local\windows-build
.\.local\windows-build\Scripts\python.exe -m pip install -r packaging/windows/requirements-build.txt .
.\.local\windows-build\Scripts\python.exe -B scripts/build_windows.py --output C:\Build\FanucRelease --work C:\Build\FanucScratch
```

Both output and work directories must be new and separate. The builder produces
the executable, portable ZIP, license notices, checksums, dependency inventory
and a local build log. The Windows file version uses the project's bounded
numeric mapping; product metadata retains the fixed release timestamp.
No vendor controller libraries are redistributed.

Run the package check against the built executable before publishing it. Upload
the executable, ZIP, license, third-party notices and checksums as release assets.
Keep raw build logs and machine-specific acceptance records outside tracked
source. Signing, native installation and controller trials are separate steps.
