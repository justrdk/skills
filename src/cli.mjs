import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as p from '@clack/prompts';
import pc from 'picocolors';
import { getGhStatus, runSetupUser } from './setup-user.mjs';
import { discoverSkills, installSkills, isSkillInstalled } from './skills.mjs';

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
  rubick install        Select Cursor/Claude and install skills
  rubick --version      Print version
  rubick --help         Show this help
`);
}

async function runInstallSkillsFlow() {
  const allSkills = discoverSkills();
  if (allSkills.length === 0) {
    p.log.error('No skills found in package.');
    return;
  }

  const targetChoice = await p.select({
    message: 'Install skills for:',
    options: [
      { value: 'cursor', label: 'Cursor', hint: '~/.cursor/skills' },
      { value: 'claude', label: 'Claude', hint: '~/.claude/skills' },
      { value: 'both', label: 'Both (Cursor + Claude)', hint: '~/.cursor/skills & ~/.claude/skills' },
      { value: 'back', label: 'Back' },
    ],
  });

  if (p.isCancel(targetChoice) || targetChoice === 'back') {
    return;
  }

  const targets = targetChoice === 'both' ? ['cursor', 'claude'] : [targetChoice];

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

  const { results, autoAdded } = installSkills({
    targets,
    selectedSkillIds,
    allSkills,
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
    return `${pc.bold(r.target.padEnd(6))}  ${r.skillId.padEnd(18)} ${badge}  ${pc.dim(r.destDir)}`;
  });

  p.note(lines.join('\n'), 'Installed skills');
  p.log.success('Skills ready. Start a new session (or restart Cursor/Claude) if they do not appear right away.');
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
          hint: 'Select Cursor or Claude, pick skills, and install',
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
