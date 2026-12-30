#!/usr/bin/env python3
"""Makes a CDJ-350 firmware file from the recipe in a build folder.

  python3 src/make_firmware.py setup                 fetch the mod sources and check the compiler
  python3 src/make_firmware.py setup --compiler      also build the compiler (Mac: 30 to 90 minutes, once)
  python3 src/make_firmware.py new NAME FROM         new folder builds/NAME with the recipe of builds/FROM
  python3 src/make_firmware.py take NAME MOD         copy one of the mods in builds/NAME to src/mods/NAME/ to edit it
  python3 src/make_firmware.py build NAME            write builds/NAME/C350MAIN.UPD

recipe.txt has one step per line, done from top to bottom:
  base experimental      the mods to start from: standard, experimental, or stock for none
  patch PATH             a patch on the mod sources
  mod PATH               a mod folder, added to the sources or put in place of the one with that name
  ram-test               for the RAM loader only: the part of src/boot/ram-test that runs after a restart
  guard                  last: after three failed starts the deck opens Pioneer's recovery program

Nothing outside src/, builds/ and the working folder is written. An existing
C350MAIN.UPD is never replaced: a change means a new version.

Recipes keep the path a build had when they were written. A build that has moved
to archived-builds/ since then is found there.
"""
import contextlib, hashlib, io, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = os.path.join(ROOT, 'builds')
ARCHIVE = os.path.join(ROOT, 'archived-builds')
STOCK = os.path.join(BUILDS, 'stock-1.14', 'C350MAIN.UPD')
STOCK_SHA = 'f3ded5970b11037a50041144a8d36bdb7f54534d001da63bdded05b71679c565'
# In hq/workspaces, because the compiler can't be built in a path with spaces.
WORK = os.environ.get('CDJ350_BUILD') or os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'workspaces', 'cdj350-firmware')
REPOS = {'cdj-850-mods': 'cd16c8737a36dbbfe41600d0d1c41dc799508ea5',
         'cdj-350-mods': 'b11e6862a65b99cebb7a9d1f20004ff4d2b2921b'}
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*-(0\.\d+)')
WARNING = 'Do not put this file on a real CDJ-350'


def stop(text):
    raise SystemExit('Stopped: ' + text)


def folder(name):
    if not NAME.fullmatch(name):
        stop('a build is named like cue-points-0.25: lower case, hyphens, and a version that starts with 0.')
    here, archived = os.path.join(BUILDS, name), os.path.join(ARCHIVE, name)
    return archived if os.path.isdir(archived) and not os.path.isdir(here) else here


def inside(path):
    """The full path of a recipe entry, which must stay in this project."""
    full = os.path.realpath(os.path.join(ROOT, path))
    if path.startswith('builds/') and not os.path.exists(full):
        full = os.path.realpath(os.path.join(ARCHIVE, path[len('builds/'):]))
    if not full.startswith(os.path.realpath(ROOT) + os.sep) or not os.path.exists(full):
        stop('not found in this project: ' + path)
    return full


def recipe(name):
    path = os.path.join(folder(name), 'recipe.txt')
    if not os.path.isfile(path):
        stop('builds/%s has no recipe.txt' % name)
    steps = []
    for number, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.split('#')[0].strip()
        if not line:
            continue
        kind, _, value = line.partition(' ')
        value = value.strip()
        if kind in ('guard', 'ram-test') and not value:
            steps.append((kind, ''))
            continue
        if kind not in ('base', 'patch', 'mod') or not value:
            stop('%s line %d is not base, patch or mod: %s' % (path, number, line))
        if kind != 'base':
            inside(value)
        steps.append((kind, value))
    bases = [value for kind, value in steps if kind == 'base']
    if bases not in (['standard'], ['experimental'], ['stock']):
        stop('recipe.txt needs one line "base standard", "base experimental" or "base stock"')
    if ('guard', '') in steps[:-1]:
        stop('the line "guard" comes once, as the last step of recipe.txt')
    if ('ram-test', '') in steps and steps[-2:] != [('ram-test', ''), ('guard', '')]:
        stop('the line "ram-test" comes right before "guard", which it needs')
    if bases == ['stock'] and any(kind == 'patch' for kind, value in steps):
        stop('"base stock" goes with "mod", "ram-test" and "guard" only')
    return bases[0], [step for step in steps if step[0] != 'base']


def sources():
    os.makedirs(WORK, exist_ok=True)
    for repo, commit in REPOS.items():
        path = os.path.join(WORK, repo)
        if not os.path.isdir(os.path.join(path, '.git')):
            print('Downloading', repo)
            subprocess.run(['git', 'clone', '-q', 'https://github.com/FruityLemonade/' + repo, path], check=True)
        head = subprocess.run(['git', '-C', path, 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
        if head != commit:
            subprocess.run(['git', '-C', path, 'checkout', '-q', commit], check=True)


def compiler():
    """The prefix of the sh-elf tools, or None."""
    own = os.path.join(WORK, 'cdj-850-mods', 'tools', 'sh-elf', 'bin', 'sh-elf-')
    for prefix in (os.environ.get('CDJ850_SH_ELF'), own):
        if prefix and os.path.exists(prefix + 'gcc'):
            return prefix
    found = shutil.which('sh-elf-gcc')
    return found[:-3] if found else None


def assemble(steps, tree):
    """A copy of the mod sources with the recipe's patches and mods."""
    shutil.copytree(os.path.join(WORK, 'cdj-850-mods'), tree,
                    ignore=shutil.ignore_patterns('.git', '__pycache__', 'sh-elf', 'src'))
    added = []
    for kind, value in steps:
        if kind in ('guard', 'ram-test'):
            continue                # added to the finished file, see cmd_build
        if kind == 'patch':
            done = subprocess.run(['patch', '-p1', '--forward', '--batch', '-i', inside(value)], cwd=tree, capture_output=True, text=True)
            if done.returncode:
                stop('%s does not fit:\n%s' % (value, done.stdout[-1500:]))
        else:
            source = inside(value)
            target = os.path.join(tree, 'mods', os.path.basename(source))
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(source, target, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
            added.append(os.path.basename(source))
    return added


def cmd_setup(*options):
    sources()
    print('Mod sources: ready in', WORK)
    if compiler():
        print('Compiler:', compiler() + 'gcc')
    elif '--compiler' in options:
        subprocess.run(['bash', os.path.join(WORK, 'cdj-850-mods', 'tools', 'sh_elf_toolchain.sh')], check=True)
        print('Compiler:', (compiler() or stop('the compiler was not built')) + 'gcc')
    else:
        print('Compiler: missing. Build it with: python3 src/make_firmware.py setup --compiler')


def cmd_new(name, base):
    target, origin = folder(name), folder(base)
    if os.path.exists(target):
        stop('builds/%s exists already. Take the next free version.' % name)
    version = NAME.fullmatch(name).group(1)
    for other in os.listdir(BUILDS) + (os.listdir(ARCHIVE) if os.path.isdir(ARCHIVE) else []):
        if other.endswith('-' + version):
            stop('version %s is taken by %s' % (version, other))
    recipe(base)
    os.makedirs(target)
    shutil.copy(os.path.join(origin, 'recipe.txt'), target)
    with open(os.path.join(ROOT, 'docs', 'templates', 'build.md'), encoding='utf-8') as f:
        text = f.read()
    title = name.rsplit('-', 1)[0].replace('-', ' ').capitalize() + ' ' + version
    with open(os.path.join(target, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(text.replace('{TITLE}', title).replace('{BASE}', base))
    print('Made builds/%s. Next: add your change to its recipe.txt.' % name)


def cmd_take(name, mod):
    if not re.fullmatch(r'[a-z0-9_]+', mod):
        stop('not a mod name: ' + mod)
    if os.path.exists(os.path.join(folder(name), 'C350MAIN.UPD')):
        stop('builds/%s is finished. Make a new version first.' % name)
    own = '/'.join(('src', 'mods', name, mod))
    if os.path.exists(os.path.join(ROOT, own)):
        stop(own + ' exists already. Edit it there; recipe.txt needs the line: mod ' + own)
    sources()
    with tempfile.TemporaryDirectory() as work:
        tree = os.path.join(work, 'tree')
        assemble(recipe(name)[1], tree)
        if not os.path.isdir(os.path.join(tree, 'mods', mod)):
            stop('no such mod: ' + mod)
        shutil.copytree(os.path.join(tree, 'mods', mod), os.path.join(ROOT, own))
    path = os.path.join(folder(name), 'recipe.txt')
    with open(path, encoding='utf-8') as f:
        lines = f.read().rstrip('\n').split('\n')
    guard = [i for i, line in enumerate(lines) if line.split('#')[0].strip() == 'guard']
    lines.insert(guard[0] if guard else len(lines), 'mod ' + own)      # guard stays last
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('Copied to %s, and added it to the recipe of %s. Edit it there.' % (own, name))


def cmd_build(name):
    base, steps = recipe(name)
    out = os.path.join(folder(name), 'C350MAIN.UPD')
    if os.path.exists(out):
        stop('builds/%s has its C350MAIN.UPD already. A change means a new version.' % name)
    readme = os.path.join(folder(name), 'README.md')
    if not os.path.isfile(readme) or WARNING not in open(readme, encoding='utf-8').read():
        stop('README.md of this build must contain "%s"; the updater looks for it.' % WARNING)
    with open(STOCK, 'rb') as f:
        stock = f.read()
    if hashlib.sha256(stock).hexdigest() != STOCK_SHA:
        stop('builds/stock-1.14/C350MAIN.UPD is not Pioneer\'s 1.14.')
    sources()
    prefix = compiler() or stop('the compiler is missing. Run: python3 src/make_firmware.py setup --compiler')
    os.environ['CDJ850_SH_ELF'] = prefix
    with tempfile.TemporaryDirectory() as work:
        tree = os.path.join(work, 'tree')
        added = assemble(steps, tree)
        sys.path[:0] = [tree + '/mods', tree + '/vendor/scripts/firmware', tree + '/vendor', os.path.join(WORK, 'cdj-350-mods')]
        import patcher  # before modelfw, which puts the other project's patcher.py first
        import modelfw, players.cdj350 as player
        chosen = [] if base == 'stock' else list(patcher.PROVEN) + (list(patcher.EXPERIMENTAL) if base == 'experimental' else [])
        for mod in added:
            patch = modelfw.mod_patch(mod, 'cdj350')
            patcher.MODS[mod] = list(patch.MODS)
            # The validator then checks that these words reach the stock functions in service mode.
            player.GATED_BOOT_POOLS = player.GATED_BOOT_POOLS | set(getattr(patch, 'GATED_BOOT_POOLS', ()))
            if mod not in chosen:
                chosen.append(mod)
        patcher.BUILDS['project'] = {'mods': tuple(chosen)}
        import payloadbuild
        log = io.StringIO()
        try:
            with contextlib.redirect_stdout(log):
                label = NAME.fullmatch(name).group(1)
                if not chosen:
                    data = stock
                else:
                    payloadbuild.build(chosen, 'cdj350')    # first by itself, so that a code error is shown in full
                    data = patcher.patch_update(stock, 'project', label, lambda text: None)
                if ('ram-test', '') in steps:
                    sys.path.insert(0, os.path.join(ROOT, 'src', 'boot', 'ram-test'))
                    import add_start
                    data = add_start.add(data, label, tree)
                if ('guard', '') in steps:
                    sys.path.insert(0, os.path.join(ROOT, 'src', 'boot', 'boot-guard'))
                    import add_guard
                    data = add_guard.add(data, label, tree)
                    chosen = chosen + ['boot guard']
        except (Exception, SystemExit) as error:
            stop('the firmware was not made.\n%s\n%s' % (log.getvalue()[-800:], str(error)[-3000:]))
    with open(out + '.part', 'wb') as f:
        f.write(data)
    os.replace(out + '.part', out)
    version = subprocess.run([prefix + 'gcc', '-dumpversion'], capture_output=True, text=True).stdout.strip()
    print('Wrote builds/%s/C350MAIN.UPD, %d bytes, made with GCC %s' % (name, len(data), version))
    print('SHA-256', hashlib.sha256(data).hexdigest())
    print('Mods:', ', '.join(chosen))
    print('It has not run yet. Open it in the emulator next.')


def main(args):
    commands = {'setup': (cmd_setup, (0, 1)), 'new': (cmd_new, (2,)), 'take': (cmd_take, (2,)), 'build': (cmd_build, (1,))}
    if not args or args[0] not in commands or len(args) - 1 not in commands[args[0]][1]:
        stop('usage:' + __doc__.split('\n\n')[1].join(['\n', '']))
    commands[args[0]][0](*args[1:])


if __name__ == '__main__':
    main(sys.argv[1:])
