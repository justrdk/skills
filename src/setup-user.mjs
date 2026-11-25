import { spawnSync } from 'node:child_process';
import * as p from '@clack/prompts';
import pc from 'picocolors';

function hasCommand(cmd) {
  const res = spawnSync(cmd, ['--version'], { encoding: 'utf8', stdio: 'pipe' });
  return !res.error && res.status === 0;
}

export function getGhStatus() {
  const versionRes = spawnSync('gh', ['--version'], { encoding: 'utf8', stdio: 'pipe' });
  if (versionRes.error || versionRes.status !== 0) {
    return { installed: false, authenticated: false, user: null, version: null };
  }

  const firstLine = (versionRes.stdout || '').split('\n')[0].trim();
  const versionMatch = firstLine.match(/gh version\s+([^\s]+)/);
  const version = versionMatch ? versionMatch[1] : firstLine;

  const authRes = spawnSync('gh', ['auth', 'status'], { encoding: 'utf8', stdio: 'pipe' });
  const combined = `${authRes.stdout || ''}\n${authRes.stderr || ''}`;
  if (authRes.error || authRes.status !== 0) {
    return { installed: true, authenticated: false, user: null, version };
  }

  const accountMatch =
    combined.match(/Logged in to [^\s]+ account ([^\s(]+)/i) ||
    combined.match(/Logged in to [^\s]+ as ([^\s(]+)/i);

  return {
    installed: true,
    authenticated: true,
    user: accountMatch ? accountMatch[1] : null,
    version,
  };
}

function printInstallInstructions() {
  const platform = process.platform;
  if (platform === 'darwin') {
    p.note('brew install gh\n\nOr download from: https://cli.github.com', 'Install GitHub CLI');
  } else if (platform === 'win32') {
    p.note('winget install --id GitHub.cli\n\nOr download from: https://cli.github.com', 'Install GitHub CLI');
  } else {
    p.note(
      'See instructions for your Linux distro:\nhttps://github.com/cli/cli/blob/trunk/docs/install_linux.md',
      'Install GitHub CLI'
    );
  }
}

export async function runSetupUser() {
  let status = getGhStatus();

  if (!status.installed) {
    p.log.warn('GitHub CLI (gh) is not installed.');

    if (process.platform === 'darwin' && hasCommand('brew')) {
      const shouldInstall = await p.confirm({
        message: 'Install GitHub CLI now with Homebrew (brew install gh)?',
        initialValue: true,
      });
      if (p.isCancel(shouldInstall) || !shouldInstall) {
        printInstallInstructions();
        return;
      }

      console.log('');
      const installRes = spawnSync('brew', ['install', 'gh'], { stdio: 'inherit' });
      console.log('');
      if (installRes.status !== 0) {
        p.log.error('Homebrew installation did not succeed.');
        printInstallInstructions();
        return;
      }
      status = getGhStatus();
    } else if (process.platform === 'win32' && hasCommand('winget')) {
      const shouldInstall = await p.confirm({
        message: 'Install GitHub CLI now with winget?',
        initialValue: true,
      });
      if (p.isCancel(shouldInstall) || !shouldInstall) {
        printInstallInstructions();
        return;
      }

      console.log('');
      const installRes = spawnSync('winget', ['install', '--id', 'GitHub.cli'], { stdio: 'inherit' });
      console.log('');
      if (installRes.status !== 0) {
        p.log.error('winget installation did not succeed.');
        printInstallInstructions();
        return;
      }
      status = getGhStatus();
    } else {
      printInstallInstructions();
      return;
    }
  }

  if (!status.installed) {
    p.log.error('gh is still not available on PATH. Restart your terminal after installing it.');
    return;
  }

  p.log.success(`GitHub CLI detected (${pc.dim(`v${status.version}`)})`);

  if (status.authenticated) {
    const who = status.user ? pc.cyan(`@${status.user}`) : 'an active account';
    const action = await p.select({
      message: `Already authenticated with GitHub as ${who}. What would you like to do?`,
      options: [
        { value: 'keep', label: 'Keep current authentication' },
        { value: 'relogin', label: 'Run gh auth login (switch or refresh account)' },
      ],
    });

    if (p.isCancel(action) || action === 'keep') {
      p.log.info('GitHub CLI is ready.');
      return;
    }
  } else {
    const shouldLogin = await p.confirm({
      message: 'GitHub CLI is not authenticated yet. Run `gh auth login` now?',
      initialValue: true,
    });
    if (p.isCancel(shouldLogin) || !shouldLogin) {
      p.log.info('Skipped GitHub authentication. You can run `gh auth login` anytime.');
      return;
    }
  }

  console.log('');
  const loginRes = spawnSync('gh', ['auth', 'login'], { stdio: 'inherit' });
  console.log('');

  if (loginRes.status !== 0) {
    p.log.error('`gh auth login` did not complete.');
    return;
  }

  const updated = getGhStatus();
  if (updated.authenticated) {
    const who = updated.user ? ` as ${pc.cyan(`@${updated.user}`)}` : '';
    p.log.success(`GitHub CLI authenticated${who}.`);
  } else {
    p.log.warn('Could not verify authentication with `gh auth status`.');
  }
}
