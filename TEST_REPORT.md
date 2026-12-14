# Test report

## Windows CI validation

The Windows x64 workflow now pins Python 3.12 and uses the exact Python executable supplied by actions/setup-python. It no longer calls the Windows py launcher, which previously selected Python 3.15 and caused dependency installation to fail with the pinned PySide6 6.10.1.

The installer now preserves the complete upstream JADX Windows GUI bundle (including adjacent launcher/runtime files) and places the bundled JRE beside the CLI distribution.

The workflow validates:

1. Python source compilation and service unit tests.
2. SHA-256 hashes of both official JADX release archives.
3. The packaged EXE and its ability to invoke the bundled JADX CLI.
4. A Java class-file decompilation smoke test that must produce a Java source file.
5. Creation and upload of the complete Windows x64 distribution ZIP.

Do not consider the Windows executable complete until a workflow run reports success and the artifact is present. A Linux source test does not substitute for Windows runtime validation.
