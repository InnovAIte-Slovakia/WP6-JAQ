#!/usr/bin/env node

// Modeled on the ai/anawave install script.
// Default: real file copies, so the consumer workspace owns its installed files; in-tree
// symlinks (per-skill references/ -> shared memory.md/whoami.md) are mirrored as symlinks. Flags:
//   --link              install with symlinks into the JAQ repository instead of copying
//                       (a regular copy stands in where symlink creation fails)
//   --flat              install skills/agents/actions directly under .kilo/<kind>
//   --as-subfolders     (default) install them under .kilo/<kind>/jaq
//   (bindings always land at .kilo/bindings — the skills reference that path verbatim)
//   --migrate           relocate a legacy .jaq-memory/skills/ tree into .memory/jaq/skills/
//   --remove-legacy     like --migrate, but also delete the .jaq-memory folder once every entry
//                       is verified to exist in .memory/jaq/skills (refused if it is a symlink
//                       or if resolvable out-of-tree links would lose their target)

const fs = require('fs');
const path = require('path');

const NAME = 'jaq';
const args = process.argv.slice(2);
const flat = args.includes('--flat');
const asSubfolders = args.includes('--as-subfolders') || !flat;
const migrate = args.includes('--migrate');
const removeLegacy = args.includes('--remove-legacy');
const linkMode = args.includes('--link') && !args.includes('--copy'); // --copy (or no flag) wins over --link
const subfoldered = new Set(['skills', 'agents', 'actions']);

function destFor(kiloDir) {
  return asSubfolders && subfoldered.has(kiloDir)
    ? path.join('.kilo', kiloDir, NAME)
    : path.join('.kilo', kiloDir);
}

// No dirsOnly: the shared skills/memory.md and skills/whoami.md must land at .kilo/skills/jaq/
// so that the per-skill references/ symlinks (../../memory.md) resolve in both link and copy mode.
install('./skills', destFor('skills'));
install('./agents', destFor('agents'));
install('./bindings', destFor('bindings'));
install(`.memory/${NAME}`, `.memory/${NAME}`);
if (migrate || removeLegacy) migrateLegacyMemory(removeLegacy);

function install(src, dest, opts) {
  const root = path.join(__dirname, '..');
  const sourcePath = path.isAbsolute(src) ? src : path.join(root, src);
  if (!fs.existsSync(sourcePath)) {
    console.log(`install: skipped ${src} (source folder does not exist)`);
    return;
  }
  if (linkMode) return link(src, dest, opts);
  return copy(src, dest, opts);
}

function copy(src, dest, { dirsOnly = false, root = null, rootDest = null } = {}) {
  const repoRoot = path.join(__dirname, '..');
  if (!path.isAbsolute(src)) src = path.join(repoRoot, src);
  if (!path.isAbsolute(dest)) dest = path.join(process.cwd(), dest);
  if (root === null) root = src;
  if (rootDest === null) rootDest = dest;
  if (path.resolve(src) === path.resolve(dest)) {
    console.log(`copy: skipped ${rel(dest)} (source and destination are the same folder)`);
    return;
  }
  fs.mkdirSync(dest, { recursive: true });
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    if (dirsOnly && !e.isDirectory()) continue;
    if (e.name === '.venv' || e.name === '__pycache__') continue; // runtime artifacts — recreated on demand
    const s = path.join(src, e.name);
    const d = path.join(dest, e.name);
    if (path.resolve(s) === path.resolve(d)) continue;
    if (e.isSymbolicLink() && (!fs.existsSync(s) || !fs.statSync(s).isFile())) continue;
    if (e.isDirectory()) copy(s, d, { dirsOnly, root, rootDest });
    else if (e.isSymbolicLink() && inTreeTarget(s, root)) mirrorSymlink(s, d, root, rootDest);
    else fs.copyFileSync(s, d);
  }
}

// True when a symlink's target resolves inside the top-level tree being copied (the destination
// tree mirrors the source tree, so the target keeps its relative position at the destination).
function inTreeTarget(s, root) {
  const rel = path.relative(root, path.resolve(path.dirname(s), fs.readlinkSync(s)));
  return rel.length > 0 && !rel.startsWith('..');
}

// Reproduce an in-tree symlink at the destination with a relative target (relocatable); a
// pre-existing regular copy or mismatched link is replaced. Out-of-tree links stay regular copies.
function mirrorSymlink(s, d, root, rootDest) {
  const resolved = path.resolve(path.dirname(s), fs.readlinkSync(s));
  const target = path.relative(path.dirname(d), path.join(rootDest, path.relative(root, resolved)));
  const existing = fs.lstatSync(d, { throwIfNoEntry: false });
  if (!existing) {
    fs.symlinkSync(target, d, 'file');
    return;
  }
  if (existing.isSymbolicLink() && fs.readlinkSync(d) === target) return;
  fs.rmSync(d, { force: true });
  fs.symlinkSync(target, d, 'file');
}

function link(src, dest, { dirsOnly = false } = {}) {
  const root = path.join(__dirname, '..');
  if (!path.isAbsolute(src)) src = path.join(root, src);
  if (!path.isAbsolute(dest)) dest = path.join(process.cwd(), dest);
  if (path.resolve(src) === path.resolve(dest)) {
    console.log(`link: skipped ${rel(dest)} (source and destination are the same folder)`);
    return;
  }
  fs.mkdirSync(dest, { recursive: true });
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    if (dirsOnly && !e.isDirectory()) continue;
    if (e.name === '.venv' || e.name === '__pycache__') continue;
    const s = path.join(src, e.name);
    const d = path.join(dest, e.name);
    if (path.resolve(s) === path.resolve(d)) continue;
    if (e.isSymbolicLink() && (!fs.existsSync(s) || !fs.statSync(s).isFile())) continue;
    linkEntry(s, d, e);
  }
}

// Symlink d -> s (relative target so the consumer workspace stays relocatable); a regular copy
// stands in when symlink creation fails (e.g. cross-device on some mounts).
function linkEntry(s, d, e) {
  const target = path.relative(path.dirname(d), s);
  const existing = fs.lstatSync(d, { throwIfNoEntry: false });
  if (existing) {
    if (
      existing.isSymbolicLink() &&
      path.resolve(path.dirname(d), fs.readlinkSync(d)) === path.resolve(s)
    ) return;
    fs.rmSync(d, { recursive: true, force: true });
  }
  try {
    fs.symlinkSync(target, d, e.isDirectory() ? 'dir' : 'file');
  } catch (err) {
    if (e.isDirectory()) fs.cpSync(s, d, { recursive: true });
    else fs.copyFileSync(s, d);
    console.log(`link: copied ${rel(d)} (symlink creation failed: ${err.code}; wrote a regular copy)`);
  }
}

function rel(p) {
  return path.relative(process.cwd(), p) || '.';
}

// Relocate the pre-.memory layout: .jaq-memory/skills/<skill>/memory -> .memory/jaq/skills/<skill>/memory
function migrateLegacyMemory(removeLegacy = false) {
  const legacyRoot = path.join(process.cwd(), '.jaq-memory');
  const legacySkills = path.join(legacyRoot, 'skills');
  if (!isRealDir(legacySkills)) {
    console.log('migration: no legacy .jaq-memory/skills folder found, nothing to migrate');
    return;
  }
  const memoryRoot = path.join(process.cwd(), '.memory', NAME, 'skills');
  let copied = 0;
  let skippedPresent = 0;
  let skippedBroken = 0;
  const deadLinks = [];   // broken symlinks: no target anywhere, nothing to lose
  const unmirrored = [];  // entries with no counterpart in .memory/jaq: deletion would lose data
  for (const skill of fs.readdirSync(legacySkills, { withFileTypes: true })) {
    if (!skill.isDirectory()) continue;
    const memoryDir = path.join(legacySkills, skill.name, 'memory');
    if (!isRealDir(memoryDir)) {
      console.log(`migration: skipped ${skill.name} (memory is not a real folder)`);
      continue;
    }
    walk(memoryDir, path.join(memoryRoot, skill.name, 'memory'));
  }
  console.log(
    `migration: ${copied} file(s) moved from legacy .jaq-memory/skills into .memory/${NAME}/skills, ` +
    `${skippedPresent} skipped (already present in .memory), ` +
    `${skippedBroken} skipped (broken or out-of-tree symlink)` +
    (removeLegacy ? '.' : '. The legacy .jaq-memory folder was left in place — remove it once verified.')
  );

  if (removeLegacy) {
    const st = fs.lstatSync(legacyRoot, { throwIfNoEntry: false });
    if (!st) {
      console.log('removal: legacy .jaq-memory no longer present, nothing to delete');
    } else if (!st.isDirectory()) {
      console.warn(`removal: kept .jaq-memory (it is not a real folder but a symlink or special file — not following it)`);
    } else if (unmirrored.length > 0) {
      console.warn(
        `removal: kept .jaq-memory — ${unmirrored.length} entr(y/ies) have no counterpart in .memory/${NAME}/skills and would be lost: ` +
        unmirrored.map(rel).join(', ')
      );
    } else {
      fs.rmSync(legacyRoot, { recursive: true, force: true });
      console.log(
        `removal: deleted legacy .jaq-memory (every entry mirrored into .memory/${NAME}/skills` +
        (deadLinks.length ? `; ${deadLinks.length} dead symlink(s) dropped: ${deadLinks.map(rel).join(', ')}` : '') +
        ')'
      );
    }
  }

  function isRealDir(p) {
    const st = fs.lstatSync(p, { throwIfNoEntry: false });
    return st !== undefined && st.isDirectory();
  }

  function walk(srcDir, destDir) {
    fs.mkdirSync(destDir, { recursive: true });
    for (const e of fs.readdirSync(srcDir, { withFileTypes: true })) {
      const src = path.join(srcDir, e.name);
      const dest = path.join(destDir, e.name);
      if (e.isDirectory()) {
        walk(src, dest);
        continue;
      }
      const destSt = fs.lstatSync(dest, { throwIfNoEntry: false });
      if (destSt) {
        if (destSt.isSymbolicLink() && !fs.existsSync(dest)) {
          fs.rmSync(dest);
          console.log(`migration: replaced ${rel(dest)} (stale dead link in .memory)`);
        } else {
          skippedPresent++;
          console.log(`migration: skipped ${rel(dest)} (already present in .memory)`);
          continue;
        }
      }
      if (e.isSymbolicLink()) {
        migrateLegacySymlink(src, dest);
        if (!fs.lstatSync(dest, { throwIfNoEntry: false })) {
          // Not mirrored. A link with a resolvable target outside the legacy tree would lose its
          // target on removal; a dead link loses nothing.
          (fs.existsSync(src) ? unmirrored : deadLinks).push(dest);
        }
        continue;
      }
      fs.copyFileSync(src, dest);
      copied++;
      console.log(`migration: moved ${rel(dest)}`);
    }
  }

  function legacyTargetOf(src) {
    return path.resolve(path.dirname(src), fs.readlinkSync(src));
  }

  // Map an in-tree legacy symlink target to its .memory destination. Unlike the anawave
  // migration, the intermediate `memory/` level is preserved, so the target lands next to
  // where walk() puts regular files: .memory/jaq/skills/<skill>/memory/<rest>.
  function legacySymlinkDest(src) {
    const resolved = legacyTargetOf(src);
    if (!resolved.startsWith(legacySkills + path.sep)) return null;
    const fromSkills = path.relative(legacySkills, resolved).split(path.sep);
    if (fromSkills.length < 3 || fromSkills[1] !== 'memory') return null;
    if (fromSkills.slice(2).includes('memory')) return null;
    return path.join(memoryRoot, ...fromSkills);
  }

  function migrateLegacySymlink(src, dest) {
    const destTarget = legacySymlinkDest(src);
    if (!destTarget) {
      skippedBroken++;
      console.log(`migration: skipped ${rel(dest)} (broken or out-of-tree symlink)`);
      return;
    }
    const legacySt = fs.statSync(destTarget, { throwIfNoEntry: false });
    if (!legacySt) {
      skippedBroken++;
      console.log(`migration: skipped ${rel(dest)} (broken or out-of-tree symlink)`);
      return;
    }
    const linkTarget = path.relative(path.dirname(dest), destTarget);
    try {
      fs.symlinkSync(linkTarget, dest, legacySt.isDirectory() ? 'dir' : 'file');
      copied++;
      console.log(`migration: symlink ${rel(dest)} -> ${linkTarget}`);
    } catch (err) {
      if (legacySt.isDirectory()) fs.cpSync(destTarget, dest, { recursive: true });
      else fs.copyFileSync(destTarget, dest);
      copied++;
      console.log(`migration: moved ${rel(dest)} (symlink creation failed: ${err.code}; wrote target content as regular file)`);
    }
  }
}
