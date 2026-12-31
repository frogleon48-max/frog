# Third-party components

Frog Compile's own code and its Frog-derived grammar, runtime, and artwork use
the MIT license in `LICENSE`. Third-party components retain their own licenses.

Standalone binaries include the Python runtime and Tcl/Tk for GUI support.
Their notices are in `third_party/Python-LICENSE.txt`, `Tcl-LICENSE.txt`, and
`Tk-LICENSE.txt`.

Nuitka is the external build-time compiler. Native programs include its runtime
support code. The applicable runtime license and notice are included as
`third_party/Nuitka-LICENSE-RUNTIME.txt` and `third_party/Nuitka-NOTICE.txt`.
The Nuitka compiler itself is a separate dependency, not vendored into this
project. See the installed Nuitka distribution for its compiler license.

The native macOS icon uses AppKit and Objective-C APIs supplied by macOS.
