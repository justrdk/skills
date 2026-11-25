import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const IGNORED_DIRS = new Set(['node_modules', 'bin', 'src', 'test', 'tests', 'dist']);

const REQUIRED_COMPANIONS = {
  deliver: ['review', 'make-pr-green'],
};

export function getTargetDir(target) {
  const home = os.homedir();
  if (target === 'cursor') return path.join(home, '.cursor', 'skills');
  if (target === 'claude') return path.join(home, '.claude', 'skills');
  throw new Error(`Unknown target: ${target}`);
}

function parseFrontmatter(markdown, fallbackName) {
  const match = markdown.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) {
    return { name: fallbackName, description: '' };
  }
  const block = match[1];
  const nameMatch = block.match(/^name:\s*(.+)$/m);
  const descMatch = block.match(/^description:\s*(.+)$/m);
  return {
    name: nameMatch ? nameMatch[1].trim() : fallbackName,
    description: descMatch ? descMatch[1].trim() : '',
  };
}

function summarizeDescription(description) {
  if (!description) return '';
  const firstClause = description.split(/\s+-\s+|\.\s+/)[0].trim();
  if (firstClause.length <= 72) return firstClause;
  return `${firstClause.slice(0, 69).trimEnd()}...`;
}

export function discoverSkills() {
  const entries = fs.readdirSync(PACKAGE_ROOT, { withFileTypes: true });
  const skills = [];

  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    if (entry.name.startsWith('.') || IGNORED_DIRS.has(entry.name)) continue;

    const srcDir = path.join(PACKAGE_ROOT, entry.name);
    const skillMdPath = path.join(srcDir, 'SKILL.md');
    if (!fs.existsSync(skillMdPath)) continue;

    const raw = fs.readFileSync(skillMdPath, 'utf8');
    const meta = parseFrontmatter(raw, entry.name);

    skills.push({
      id: entry.name,
      name: meta.name,
      description: meta.description,
      summary: summarizeDescription(meta.description),
      srcDir,
      skillMdPath,
    });
  }

  return skills.sort((a, b) => a.id.localeCompare(b.id));
}

export function isSkillInstalled(skillId, target, baseDirs = null) {
  const root = baseDirs?.[target] ?? getTargetDir(target);
  const skillMd = path.join(root, skillId, 'SKILL.md');
  return fs.existsSync(skillMd);
}

export function transformForClaude(content) {
  let out = content.replaceAll('~/.cursor/skills/', '~/.claude/skills/');

  out = out.replace(
    /^\|\s*(explorer[^|]*|implementer|fixer[^|]*|reviewer|make-pr-green)\s*\|\s*`[^`]+`\s*\|$/gm,
    (_line, role) => {
      const trimmed = role.trim();
      const model = trimmed.startsWith('reviewer') ? 'opus' : 'sonnet';
      return `| ${trimmed} | \`${model}\` |`;
    }
  );

  out = out.replaceAll('`generalPurpose`', '`general-purpose`');
  out = out.replace(/\bAskQuestion\b/g, 'AskUserQuestion');
  out = out.replaceAll('`GetDynamicTools`', '`ToolSearch`');
  out = out.replaceAll('poll with AwaitShell', 'wait on it with TaskOutput');
  out = out.replaceAll(
    'call `AwaitShell` (`block_until_ms: 0`, `shell_id`) to consume its exit notification',
    'check `TaskOutput` (`block: false`) if needed'
  );

  return out;
}

function pathExistsOrSymlink(targetPath) {
  try {
    return fs.lstatSync(targetPath);
  } catch {
    return null;
  }
}

export function resolveWithCompanions(selectedIds, availableIds) {
  const resolved = new Set(selectedIds);
  const autoAdded = [];

  for (const id of selectedIds) {
    const companions = REQUIRED_COMPANIONS[id] || [];
    for (const companion of companions) {
      if (availableIds.has(companion) && !resolved.has(companion)) {
        resolved.add(companion);
        autoAdded.push(companion);
      }
    }
  }

  return {
    skillIds: Array.from(resolved),
    autoAdded,
  };
}

export function installSkills({ targets, selectedSkillIds, allSkills, baseDirs = null }) {
  const skillMap = new Map(allSkills.map((s) => [s.id, s]));
  const availableIds = new Set(skillMap.keys());
  const { skillIds, autoAdded } = resolveWithCompanions(selectedSkillIds, availableIds);

  const results = [];

  for (const target of targets) {
    const targetRoot = baseDirs?.[target] ?? getTargetDir(target);
    fs.mkdirSync(targetRoot, { recursive: true });

    for (const skillId of skillIds) {
      const skill = skillMap.get(skillId);
      if (!skill) continue;

      const destDir = path.join(targetRoot, skill.id);
      const existingStat = pathExistsOrSymlink(destDir);

      if (existingStat) {
        if (target === 'cursor' && existingStat.isSymbolicLink()) {
          try {
            if (fs.realpathSync(destDir) === fs.realpathSync(skill.srcDir)) {
              results.push({
                target,
                skillId: skill.id,
                destDir,
                status: 'linked',
              });
              continue;
            }
          } catch {
            // Broken symlink; remove below and reinstall cleanly.
          }
        }

        if (existingStat.isSymbolicLink()) {
          fs.unlinkSync(destDir);
        } else {
          fs.rmSync(destDir, { recursive: true, force: true });
        }
      }

      fs.cpSync(skill.srcDir, destDir, { recursive: true });

      if (target === 'claude') {
        const destSkillMd = path.join(destDir, 'SKILL.md');
        const raw = fs.readFileSync(destSkillMd, 'utf8');
        fs.writeFileSync(destSkillMd, transformForClaude(raw), 'utf8');
      }

      results.push({
        target,
        skillId: skill.id,
        destDir,
        status: existingStat ? 'updated' : 'installed',
      });
    }
  }

  return { results, autoAdded };
}
