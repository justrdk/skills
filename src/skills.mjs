import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const IGNORED_DIRS = new Set(['node_modules', 'bin', 'src', 'test', 'tests', 'dist']);

const REQUIRED_COMPANIONS = {
  deliver: ['review', 'make-pr-green'],
  'swarm-deliver': ['review', 'make-pr-green'],
};

export const CLAUDE_DELIVER_ROLES = [
  { role: 'explorer', defaultModel: 'sonnet', defaultEffort: 'high', hint: 'Codebase exploration during planning' },
  { role: 'implementer', defaultModel: 'sonnet', defaultEffort: 'high', hint: 'Implements the feature' },
  { role: 'fixer (S findings)', defaultModel: 'sonnet', defaultEffort: 'high', hint: 'Fixes small review findings' },
  { role: 'fixer (M+ findings / retries)', defaultModel: 'sonnet', defaultEffort: 'high', hint: 'Fixes medium/large findings or retries' },
  { role: 'reviewer', defaultModel: 'opus', defaultEffort: 'high', hint: 'Independent plan and code review' },
  { role: 'make-pr-green', defaultModel: 'sonnet', defaultEffort: 'high', hint: 'Addresses PR feedback and CI failures' },
];

const CLAUDE_DEFAULT_MODELS = Object.fromEntries(
  CLAUDE_DELIVER_ROLES.map((entry) => [entry.role, entry.defaultModel])
);
const CLAUDE_DEFAULT_EFFORTS = Object.fromEntries(
  CLAUDE_DELIVER_ROLES.map((entry) => [entry.role, entry.defaultEffort])
);

export function getTargetDir(target) {
  const home = os.homedir();
  if (target === 'cursor') return path.join(home, '.cursor', 'skills');
  if (target === 'claude') return path.join(home, '.claude', 'skills');
  // Global Antigravity customizations dir, shared by the desktop app and the agy CLI.
  if (target === 'antigravity') return path.join(home, '.gemini', 'config', 'skills');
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

export function transformForClaude(content, claudeModels = null) {
  let out = content.replace(/^> \*\*Cursor-only copy:\*\*[^\n]*\r?\n(?:\r?\n)?/m, '');
  out = out.replaceAll('~/.cursor/skills/', '~/.claude/skills/');

  out = out.replace(
    /^\| Role \| Task `model` slug \|\r?\n\|---\|---\|$/m,
    '| Role | Task `model` | Reasoning effort |\n|---|---|---|'
  );
  out = out.replace(
    /^\| planner(?: \(handson only\))? \| you, the chat's own model - no subagent \|$/m,
    "| planner | you, the chat's own model - no subagent | — |"
  );
  out = out.replace(
    /^\|\s*(explorer[^|]*|implementer|fixer[^|]*|reviewer|make-pr-green)\s*\|\s*`[^`]+`\s*\|$/gm,
    (_line, role) => {
      const trimmed = role.trim();
      const defaultModel =
        CLAUDE_DEFAULT_MODELS[trimmed] ?? (trimmed.startsWith('reviewer') ? 'opus' : 'sonnet');
      const defaultEffort = CLAUDE_DEFAULT_EFFORTS[trimmed] ?? 'high';
      const override = claudeModels?.[trimmed];
      const model = typeof override === 'string' ? override : (override?.model || defaultModel);
      const effort = typeof override === 'object' && override?.effort ? override.effort : defaultEffort;
      return `| ${trimmed} | \`${model}\` | \`${effort}\` |`;
    }
  );
  out = out.replace(
    'Pass the slug as the `model` parameter on **every** subagent spawn.',
    'Pass the `model` (and `effort` when not `inherit`) on **every** subagent spawn.'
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

// Antigravity subagents accept only `inherit | flash_lite | flash | pro` as `Model`.
// Explorer and S-effort fixers use `flash` for fast execution; writers/M+ fixers/CI run on `pro`;
// reviewer uses `inherit` (fresh context; cross-model when chat isn't `pro`).
const ANTIGRAVITY_ROLE_MODELS = {
  explorer: 'flash',
  'fixer (S findings)': 'flash',
  reviewer: 'inherit',
};
const ANTIGRAVITY_DEFAULT_MODEL = 'pro';

export function transformForAntigravity(content) {
  // Strip Cursor-only runtime redirect and `disable-model-invocation` so Antigravity
  // (including harnesses like t3code that pass `/deliver` as text) lists the skill natively.
  let out = content.replace(/^> \*\*Cursor-only copy:\*\*[^\n]*\r?\n(?:\r?\n)?/m, '');
  out = out.replace(/^disable-model-invocation:\s*true\r?\n/m, '');
  out = out.replaceAll('~/.cursor/skills/', '~/.gemini/config/skills/');
  out = out.replaceAll('AGENTS.md, CLAUDE.md,', 'AGENTS.md, GEMINI.md, CLAUDE.md,');
  if (!out.includes('`.agents/rules`, `.cursor/rules`')) {
    out = out.replaceAll('`.cursor/rules`', '`.agents/rules`, `.cursor/rules`');
  }
  out = out.replaceAll('CLAUDE.md, .cursor/rules,', 'CLAUDE.md, .agents/rules, .cursor/rules,');

  // Model table.
  out = out.replace(
    /^\|\s*(explorer[^|]*|implementer|fixer[^|]*|reviewer|make-pr-green)\s*\|\s*`[^`]+`\s*\|$/gm,
    (_line, role) => {
      const trimmed = role.trim();
      const roleKey = trimmed.split(/\s+/)[0];
      const model =
        ANTIGRAVITY_ROLE_MODELS[trimmed] ??
        ANTIGRAVITY_ROLE_MODELS[roleKey] ??
        ANTIGRAVITY_DEFAULT_MODEL;
      return `| ${trimmed} | \`${model}\` |`;
    }
  );
  out = out.replaceAll('| Role | Task `model` slug |', '| Role | `invoke_subagent` `Model` |');
  out = out.replace(
    /^- Pass the slug as the `model` parameter on \*\*every\*\* subagent spawn\. The reviewer must be a different model than the one that wrote the code\.$/m,
    '- Pass the value as the `Model` parameter of `invoke_subagent` on **every** subagent spawn. Prefer a different model for the reviewer than the one that wrote the code when available (`inherit` gives cross-model review when your chat is not `pro`; if your chat is already `pro`, keep `inherit` rather than downgrading the reviewer to `flash`, relying on its fresh independent context). Never shell out to external agent CLIs (`agent`, `cursor-agent`, `claude`, `codex`) to spawn subagents or reviews — always stay inside Antigravity via `invoke_subagent`.'
  );
  out = out.replace(
    /If a slug is rejected as invalid\/unavailable, retry that spawn once with `model` omitted \(it inherits yours\)/g,
    'If a model is rejected as invalid/unavailable, retry that spawn once with `Model: inherit`'
  );

  // Subagents.
  out = out.replace(
    /`Task` subagent \(`generalPurpose`, ([^,)]+?) model(, foreground)?(, [^)]*)?\)/g,
    (_m, role, foreground, rest = '') =>
      `\`invoke_subagent\` (TypeName \`self\`, ${role} model${rest}${foreground ? '; wait for its completion message' : ''})`
  );
  out = out.replaceAll(
    'use `explore` subagents (explorer model)',
    'use `research` subagents (`invoke_subagent` TypeName `research`, explorer model)'
  );
  out = out.replaceAll(
    'use `explore` subagents',
    'use `research` subagents (`invoke_subagent` TypeName `research`, `Model: flash`)'
  );

  // Questions, MCP discovery, web fetch.
  out = out.replace(/\bAskQuestion\b/g, '`ask_question`');
  out = out.replace(
    /Call `GetDynamicTools` with a pattern built from the service name and host \(e\.g\. `notion`, `jira\|atlassian`, `linear`\), or with no arguments to list the catalog\. Read the matching tool schemas,/g,
    'Check your tool list for MCP tools whose names match the service name and host (e.g. `notion`, `jira|atlassian`, `linear`). Read the matching tool schemas,'
  );
  out = out.replace(
    /find a connected MCP namespace for it with `GetDynamicTools` \(search by service name\/host\)/g,
    'find connected MCP tools for it in your tool list (match by service name/host)'
  );
  out = out.replaceAll(
    'If the namespace reports it needs authentication, call its `mcp_auth` once, then retry.',
    'If an MCP server reports it needs authentication, note that it needs auth in Antigravity MCP settings and fall back to the next method below.'
  );
  out = out.replaceAll(
    '; if it needs authentication, call its `mcp_auth` once and retry.',
    '; if it needs authentication, note that it needs auth in Antigravity MCP settings and fall back to the next method.'
  );
  out = out.replaceAll('`WebFetch` the URL', 'fetch the URL with an available web/URL tool (or `curl -sL`)');
  out = out.replaceAll('`WebFetch`', 'a web/URL fetch tool');

  // Dependency wait (deliver): no cursor-subscriptions MCP; use native `schedule` (no shell `sleep`).
  out = out.replace(
    /^(\s*)1\. \*\*`cursor-subscriptions` MCP\*\*.*$/m,
    '$11. **Webhook subscriptions:** not available in Antigravity; skip this and rely on the scheduled check below.'
  );
  out = out.replace(
    /^(\s*)2\. \*\*Quiet `gh` fallback\/timeout watcher\*\*.*$/m,
    '$12. **Scheduled `gh` watcher** (guarantees periodic checks and a wake at the 4h deadline without using shell `sleep`): call `schedule` once with `CronExpression: "*/2 * * * *"`, `MaxIterations: 120` (or fewer to match `<remaining>`), and a concise `Prompt` naming the dependency(ies) and `<wait_deadline>` (leave `IsDaemon` unset/false). Record its TaskId.'
  );
  out = out.replaceAll(
    'call `list_subscriptions` and `unsubscribe` every active subscription from this wait, and if the shell watcher is still running, kill its `pid` and call `AwaitShell` (`block_until_ms: 0`, `shell_id`) to consume its exit notification.',
    'if the scheduled watcher is still active, cancel it with `manage_task` (`kill`, its TaskId).'
  );
  out = out.replaceAll(
    'keep active subscriptions, re-arm the background shell watcher only if it exited',
    'keep the active schedule (re-arm it only if it finished/stopped)'
  );

  out = out.replaceAll(' (e.g. an unrelated repo PR triggered the subscription)', '');

  // Waiting on CI (make-pr-green).
  out = out.replaceAll(
    'in the background and poll with AwaitShell',
    'as a background `run_command` (`WaitMsBeforeAsync: 500`, `NotificationTimeoutSeconds: 1800`) and wait for its notification (check progress with `manage_task` `status`)'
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

export function installSkills({
  targets,
  selectedSkillIds,
  allSkills,
  baseDirs = null,
  claudeModels = null,
}) {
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

      const transform =
        target === 'claude'
          ? transformForClaude
          : target === 'antigravity'
            ? transformForAntigravity
            : null;
      if (transform) {
        const destSkillMd = path.join(destDir, 'SKILL.md');
        const raw = fs.readFileSync(destSkillMd, 'utf8');
        const transformed =
          target === 'claude' ? transform(raw, claudeModels) : transform(raw);
        fs.writeFileSync(destSkillMd, transformed, 'utf8');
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
