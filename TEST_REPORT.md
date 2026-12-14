# Test report

## Local source validation (performed in the authoring environment)

| Check | Result |
|---|---|
| Python source compilation | Passed |
| JADX service unit tests | 3 passed |
| Windows EXE generation | Not run here (Linux host) |
| Windows runtime execution | Pending Windows CI workflow |
| Packaged JADX CLI version test | Pending Windows CI workflow |
| Packaged class-file decompilation test | Pending Windows CI workflow |

## Windows CI validation

The workflow `.github/workflows/windows-build.yml` is configured to run on `windows-latest` and:

1. Install Python 3.12, pytest and a JDK.
2. Compile Python source and run the unit tests.
3. Download the official JADX CLI and Windows-with-JRE release archives and verify SHA-256 digests.
4. Build the onedir Windows executable.
5. Execute `ApkCodeWorkbench.exe --self-test` to verify the bundled JADX CLI can run.
6. Compile `SmokeFixture.java` and execute `--decompile-smoke-test`, confirming that JADX emits a Java source file.
7. Upload the complete Windows distribution as a ZIP artifact.

A successful GitHub Actions run is required before claiming the Windows executable was built and runtime-tested. Source-level tests on Linux do not prove the Windows executable works.
