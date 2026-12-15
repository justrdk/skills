import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as p from '@clack/prompts';
import pc from 'picocolors';
import { getGhStatus, runSetupUser } from './setup-user.mjs';
import {
  CLAUDE_DELIVER_ROLES,
  discoverSkills,
  installSkills,
  isSkillInstalled,
} from './skills.mjs';

const PACKAGE_JSON_PATH = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  '..',
  'package.json'
);

function getVersion() {
  try {
    const pkg = JSON.parse(fs.readFileSync(PACKAGE_JSON_PATH, 'utf8'));
    return pkg.version || '0.0.0';
  } catch {
    return '0.0.0';
  }
}

function printHelp(version) {
  console.log(`rubick v${version} (rubick-ai)

Usage:
  rubick                Launch interactive menu
  rubick setup-user     Check and authenticate GitHub CLI (gh)
  rubick install        Select Cursor/Claude/Antigravity and install skills
  rubick --version      Print version
  rubick --help         Show this help
`);
}

const CLAUDE_MODEL_CHOICES = ['sonnet', 'opus', 'fable', 'haiku', 'inherit'];
const CLAUDE_EFFORT_CHOICES = ['inherit', 'low', 'medium', 'high', 'xhigh', 'max'];

async function promptClaudeDeliverModels() {
  const customize = await p.confirm({
    message:
      'Customize Claude Code models & reasoning effort per role for deliver? (default: reviewer = opus, others = sonnet, effort = high)',
    initialValue: false,
  });

  if (p.isCancel(customize)) {
    return null;
  }
  if (!customize) {
    return {};
  }

  p.log.info("Planner stays on the chat's own model.");

  const models = {};
  for (const { role, defaultModel, defaultEffort, hint } of CLAUDE_DELIVER_ROLES) {
    const orderedChoices = [
      defaultModel,
      ...CLAUDE_MODEL_CHOICES.filter((m) => m !== defaultModel),
    ];
    const options = [
      ...orderedChoices.map((model) => ({
        value: model,
        label: model === defaultModel ? `${model} (default)` : model,
      })),
      { value: '__custom__', label: 'custom', hint: 'Enter a custom model ID' },
    ];

    const choice = await p.select({
      message: `Claude model for ${pc.cyan(role)} (${hint}):`,
      options,
      initialValue: defaultModel,
    });

    if (p.isCancel(choice)) {
      return null;
    }

    let selectedModel = choice;
    if (choice === '__custom__') {
      const custom = await p.text({
        message: `Custom model ID for ${pc.cyan(role)}:`,
        placeholder: defaultModel,
        validate(value) {
          if (!value || !value.trim()) {
            return 'Model ID cannot be empty';
          }
        },
      });
      if (p.isCancel(custom)) {
        return null;
      }
      selectedModel = custom.trim();
    }

    const orderedEfforts = [
      defaultEffort,
      ...CLAUDE_EFFORT_CHOICES.filter((level) => level !== defaultEffort),
    ];
    const effort = await p.select({
      message: `Reasoning effort for ${pc.cyan(role)}:`,
      options: orderedEfforts.map((level) => ({
        value: level,
        label:
          level === defaultEffort
            ? `${level} (default)`
            : level === 'inherit'
              ? 'inherit (use session effort)'
              : level,
      })),
      initialValue: defaultEffort,
    });

    if (p.isCancel(effort)) {
      return null;
    }

    models[role] = { model: selectedModel, effort };
  }

  return models;
}

async function runInstallSkillsFlow() {
  const allSkills = discoverSkills();
  if (allSkills.length === 0) {
    p.log.error('No skills found in package.');
    return;
  }

  const targets = await p.multiselect({
    message: 'Install skills for (space to toggle, enter to confirm):',
    options: [
      { value: 'cursor', label: 'Cursor', hint: '~/.cursor/skills' },
      { value: 'claude', label: 'Claude', hint: '~/.claude/skills' },
      {
        value: 'antigravity',
        label: 'Antigravity (desktop + CLI)',
        hint: '~/.gemini/config/skills',
      },
    ],
    required: true,
  });

  if (p.isCancel(targets)) {
    return;
  }

  const selectedSkillIds = await p.multiselect({
    message: 'Select skills to install (space to toggle, a to toggle all, enter to confirm):',
    options: allSkills.map((skill) => {
      const installedEverywhere = targets.every((t) => isSkillInstalled(skill.id, t));
      const statusTag = installedEverywhere ? ' [installed]' : '';
      return {
        value: skill.id,
        label: `${skill.id}${pc.dim(statusTag)}`,
        hint: skill.summary,
      };
    }),
    initialValues: allSkills.map((s) => s.id),
    required: true,
  });

  if (p.isCancel(selectedSkillIds)) {
    return;
  }

  let claudeModels = null;
  if (targets.includes('claude') && selectedSkillIds.includes('deliver')) {
    claudeModels = await promptClaudeDeliverModels();
    if (claudeModels === null) {
      return;
    }
  }

  const { results, autoAdded } = installSkills({
    targets,
    selectedSkillIds,
    allSkills,
    claudeModels,
  });

  if (autoAdded.length > 0) {
    p.log.info(
      `Auto-included required companion skill(s) for deliver: ${pc.cyan(autoAdded.join(', '))}`
    );
  }

  const lines = results.map((r) => {
    const badge =
      r.status === 'linked'
        ? pc.cyan('linked')
        : r.status === 'updated'
          ? pc.yellow('updated')
          : pc.green('installed');
    return `${pc.bold(r.target.padEnd(11))}  ${r.skillId.padEnd(18)} ${badge}  ${pc.dim(r.destDir)}`;
  });

  p.note(lines.join('\n'), 'Installed skills');
  p.log.success('Skills ready. Start a new session (or restart Cursor/Claude/Antigravity) if they do not appear right away.');
}

export async function runCli(args = []) {
  const version = getVersion();

  if (args.includes('--version') || args.includes('-v')) {
    console.log(version);
    return;
  }

  if (args.includes('--help') || args.includes('-h')) {
    printHelp(version);
    return;
  }

  console.log('');
  p.intro(`${pc.bgGreen(pc.black(' rubick '))} ${pc.dim(`v${version}`)}`);

  if (args[0] === 'setup-user') {
    await runSetupUser();
    p.outro('Done.');
    return;
  }

  if (args[0] === 'install' || args[0] === 'install-skills') {
    await runInstallSkillsFlow();
    p.outro('Done.');
    return;
  }

  while (true) {
    const gh = getGhStatus();
    const ghHint = !gh.installed
      ? 'gh not installed'
      : gh.authenticated
        ? `gh ready${gh.user ? ` (@${gh.user})` : ''}`
        : 'gh not logged in';

    const action = await p.select({
      message: 'Choose an option:',
      options: [
        {
          value: 'setup-user',
          label: 'setup-user',
          hint: `Configure GitHub CLI (${ghHint})`,
        },
        {
          value: 'install-skills',
          label: 'install skills',
          hint: 'Select Cursor, Claude and/or Antigravity, pick skills, and install',
        },
        {
          value: 'exit',
          label: 'exit',
        },
      ],
    });

    if (p.isCancel(action) || action === 'exit') {
      p.outro('Bye!');
      return;
    }

    if (action === 'setup-user') {
      await runSetupUser();
    } else if (action === 'install-skills') {
      await runInstallSkillsFlow();
    }
  }
}
