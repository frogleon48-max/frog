# Third-party components

Frog's own source, editor extension, and artwork are distributed under the MIT
license in `LICENSE`. Third-party components retain their own licenses.

The standalone release includes the Python runtime and Tcl/Tk for the GUI,
packaged with the PyInstaller bootloader. Their license notices are included in
`third_party/`:

- Python: Python Software Foundation license and notices in `Python-LICENSE.txt`.
- Tcl: license and notices in `Tcl-LICENSE.txt`.
- Tk: license and notices in `Tk-LICENSE.txt`.
- PyInstaller: `PyInstaller-COPYING.txt`, including its bootloader exception
  permitting distribution of applications under their own license.

Pillow is used only by the icon build script. It is not required to run Frog.
The native macOS launcher also uses system AppleScript, AppKit and Objective-C
runtime APIs provided by macOS.
