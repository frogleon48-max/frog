"""User-facing documentation for Frog's built-in help system."""

VERSION = '2.0.1'

OVERVIEW = '''Frog help

frog.help()                 Show this guide.
frog.help("global")         Read about a language feature.
frog.help("json.load")      Read about a library function.
frog.help(Person)           Inspect a Frog class.
frog.help(Person.method)    Inspect a Frog function or method.

Entry: hello.frog runs File hello { deffunc main() { ... } }.
Language: File, classobj, deffunc, thisobj, global, import, imports, if, while, for, return.
Built-ins: output, input, int, float, str, bool, len, type, range.
Version: frog.version (also frog --version / frogc --version).
Libraries (require import): gui, json, time, pathlib, os.
Use frog.help("topics") to list all documented topics.
Documentation: README.md (English), README.zh-CN.md (Chinese).
'''

TOPICS = {
    'thisobj': '''deffunc method(thisobj, ...)
The first parameter named thisobj is automatically bound to the receiving
instance. Read or write its fields with thisobj.name and call methods with
thisobj.method(). Constructors use init(thisobj, ...). The legacy classobj Main entry with main(thisobj) creates
and initializes a Main instance before entering main.
The former name self is now an ordinary parameter and is not auto-bound.''',
    'global': '''global name[, other_name, ...]
Declare names as global throughout the current function. Reads and writes use
the program's global namespace. Assignment without global creates a local.
Declare global before using or assigning the name; parameters cannot be global.

count = 0
classobj Main {
    deffunc add() { global count; count++; }
    deffunc main() { add(); output.print(count); }
}''',
    'classobj': 'classobj Name { ... }\nDefine a class. Construct with Name(...). Nested classes use Outer.Inner(...).',
    'deffunc': 'deffunc name(parameters) { ... }\nDefine a function. An initial thisobj parameter binds the receiving instance.',
    'init': 'deffunc init(thisobj, ...) { ... }\nRuns during object construction. May return only null.',
    'import': 'import json\nimport time as clock\nfrom pathlib import Path\nImport a built-in library. Function imports are local unless declared global.',
    'if': 'if(condition) { ... } else if(condition) { ... } else { ... }\nRun a block conditionally. Comma-separated conditions mean AND.',
    'while': 'while(condition) { ... }\nRepeat while the condition is true. Supports break and continue.',
    'for': 'for(i=0; i<5; i++) { ... }\nfor(item in iterable) { ... }\nRepeat a block. Supports break and continue.',
    'return': 'return value\nreturn\nFinish the current function. A bare return produces null. Tail calls are optimized.',
    'output': 'output.print(value, ...)\nPrint values separated by spaces, followed by a newline. No import required.',
    'input': 'input(prompt)\nRead a line of user input as a string. The prompt is optional. No import required.\nThe legacy input.read(prompt) interface remains available.',
    'int': 'int(value)\nConvert one value to an integer.',
    'float': 'float(value)\nConvert one value to a floating-point number.',
    'str': 'str(value)\nConvert one value to Frog text. Booleans use true/false; null uses null.',
    'bool': 'bool(value)\nConvert one value to a boolean.',
    'len': 'len(value)\nReturn the length of a string, array, or other supported container.',
    'type': 'type(value)\nReturn a type object. Compare with == or !=; inspect __name__, __qualname__, __module__.',
    'os': 'import os\nos.run(command)\nRun a system shell command synchronously and return its OS status.',
    'os.run': 'os.run(command)\nLike Python os.system. On macOS/Linux, returns an encoded wait status.',
    'json': 'import json\njson.loads(text) parses JSON text. json.load(path) reads a JSON file.\nAccess objects with data["key"] and arrays with data[index].',
    'json.loads': 'json.loads(text)\nParse JSON text. Objects become dictionaries, arrays become lists, and null becomes null.',
    'json.load': 'json.load(path, encoding="utf-8")\nRead JSON from a file path (string or pathlib Path), relative to the current directory.',
    'time': 'import time\nFunctions: sleep, time, monotonic, perf_counter, strftime, localtime, gmtime, ctime.\nArguments follow the corresponding Python functions.',
    'time.sleep': 'time.sleep(seconds)\nPause execution. In GUI callbacks, prefer window.after(milliseconds, callback).',
    'pathlib': 'from pathlib import Path\nPath(path), Path.cwd(), Path.home(). Join paths with /.\nRead/write: read_text, write_text, read_bytes, write_bytes.\nQuery: exists, is_file, is_dir, stat. Traverse: iterdir, glob, rglob.',
    'pathlib.Path': 'Path(path)\nCreate a path. Common methods: read_text, write_text, mkdir, exists, glob, resolve.\nCommon attributes: name, stem, suffix, parent, parts. See README for the full subset.',
    'gui': 'import gui\nCreate Window, Label, Button, Entry, Frame. Layout with pack/grid/place.\nUse window.mainloop() or gui.run(). Pass callbacks without calling them: command=clicked.',
    'gui.Window': 'gui.Window(title="frog", width=480, height=320)\nCreate a Frog window. Methods: mainloop, after, close, quit, withdraw, title, geometry.',
    'frog': 'frog.help(topic)\nBuilt-in Frog documentation. No import required. The topic is optional.',
    'frog.help': 'frog.help([topic])\nPrint help for a string topic, class, instance, function, type, or imported module.\nWithout a topic, print an overview. Returns null; does not open an interactive pager.',
}
TOPICS['output.print'] = TOPICS['output']
TOPICS['input.read'] = TOPICS['input']

TOPICS["File"] = 'hello.frog: File hello { deffunc main() { ... } }\nThe entry File must match the source filename (without .frog, case-sensitive).\nOnly the matching File in the root source runs main(); imports do not call main().\nA source can contain multiple File blocks with functions and classobj classes.\nimport tools: import File tools or load tools.frog beside the importing source.\nimport "lib/tools.frog" as tools: load a relative source path.\nimports is an alias for import. from tools import add as plus selects a member.\nEach File has its own globals and initializes once. Native builds embed dependencies.'
TOPICS["imports"] = TOPICS["File"]
TOPICS["import"] += "\n\n" + TOPICS["File"]

TOPICS["range"] = "range(stop)\nrange(start, stop[, step])\nGenerate an integer sequence without allocating a list; stop is excluded.\nUse for(i in range(5)) { output.print(i); }. Negative steps are supported; step cannot be zero."
TOPICS["frog.version"] = "frog.version\nThe installed Frog language version: " + VERSION
TOPICS["frog"] += "\n" + TOPICS["frog.version"]
