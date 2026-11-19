"""Local import graph. Run from backend with python -m workspace.cli.repo_graph."""
import argparse
import ast
import json
from pathlib import Path
import subprocess

from workspace.core.paths import simple_paths

ROOT = Path(__file__).resolve().parents[4]
FRONTEND = ROOT / 'bim-main/frontend'
WEB = ('.ts', '.tsx', '.js', '.jsx', '.mjs')


def python_imports(file, files):
    tree = ast.parse(file.read_bytes(), filename=str(file))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module] if node.module else []
            modules.extend('.'.join(filter(None, (node.module, alias.name))) for alias in node.names)
        else:
            continue
        level = getattr(node, 'level', 0)
        roots = [file.parents[level - 1]] if level else [file.parent, ROOT / 'bim-main/backend', ROOT]
        for module in modules:
            for root in roots:
                path = root.joinpath(*module.split('.'))
                match = next((p for p in (path.with_suffix('.py'), path / '__init__.py') if p in files), None)
                if match:
                    yield match
                    break


def web_imports(files):
    # esbuild parses JS/TS without executing imports or writing build products.
    script = """
    const entries = JSON.parse(require('node:fs').readFileSync(0,'utf8'))
    const {inputs} = require('esbuild').buildSync({entryPoints: entries, outdir: 'out',
        format: 'esm', bundle: true, external: ['*'], write: false, metafile: true, logLevel: 'silent'}).metafile
    process.stdout.write(JSON.stringify(inputs))
    """
    entries = [str(file) for file in files if file.suffix in WEB]
    if not entries:
        return
    result = subprocess.run(['node', '-e', script], cwd=FRONTEND, input=json.dumps(entries),
                            text=True, stdout=subprocess.PIPE, check=True)
    for name, info in json.loads(result.stdout).items():
        file = (FRONTEND / name).resolve()
        for row in info['imports']:
            if not row['path'].startswith('.'):
                continue
            path = (file.parent / row['path']).resolve()
            candidates = [path, *(Path(str(path) + ext) for ext in WEB),
                          *(path / ('index' + ext) for ext in WEB)]
            match = next((candidate for candidate in candidates if candidate in files), None)
            if match:
                yield file, match


def graph():
    listing = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard',
                                       '--', '*.py', *('*' + suffix for suffix in WEB)], cwd=ROOT)
    files = {ROOT / name for name in listing.decode().split('\0') if name}
    files = {file for file in files if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(ROOT)}
    imports = {file: set() for file in files}
    for file in files:
        if file.suffix == '.py':
            imports[file].update(python_imports(file, files))
    for file, target in web_imports(files):
        imports[file].add(target)
    return {str(file.relative_to(ROOT)): sorted(str(dep.relative_to(ROOT)) for dep in imports[file] - {file})
            for file in sorted(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths', nargs=2, metavar=('FROM', 'TO'), help='Two repo-relative filenames')
    args = parser.parse_args()
    imports = graph()
    if not args.paths:
        print(json.dumps(imports, indent=2))
        return
    start, target = args.paths
    if start == target or any(name not in imports for name in args.paths):
        parser.error('Choose two different files in the import graph')
    adjacency = {name: [(dep, dep) for dep in deps] for name, deps in imports.items()}
    result = {'paths': [], 'traversedEdges': 0, 'workLimitReached': False, 'graphDepthReached': False,
              'truncated': False}
    for path in simple_paths(adjacency, start, target, 24, 100000, result):
        if len(result['paths']) == 50:
            result['truncated'] = True
            break
        result['paths'].append([start, *path])
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
