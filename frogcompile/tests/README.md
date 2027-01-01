# Frog tests

Normal feature tests use the current `File` entry syntax. Inline source snippets
usually use `File demo`; tests that create a `.frog` file use a matching File
name, such as `File forever` for `forever.frog`.

`test_legacy_compat.py` intentionally keeps the old `classobj Main` entry to
verify backward compatibility. Other `classobj` declarations test real classes
and nested classes; File is a module and does not replace the class keyword.

Run the suite from this edition's project directory:

```sh
python3 -m unittest -q
```
