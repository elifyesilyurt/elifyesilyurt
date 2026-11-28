import { mkdir, writeFile } from 'node:fs/promises';

const username = 'elifyesilyurt';
const token = process.env.GITHUB_TOKEN;
const response = await fetch(`https://api.github.com/users/${username}/repos?per_page=100&sort=pushed`, {
  headers: { Accept: 'application/vnd.github+json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
});
if (!response.ok) throw new Error(`GitHub API returned ${response.status}`);
const repos = await response.json();
const exclude = new Set([username]);
const featured = new Set(['Microsoft-EcoRAG-Lab', 'SAM-Automated-Segmentation', 'global-water-usage-analysis']);
const rows = repos.filter(repo => !repo.fork && !exclude.has(repo.name) && !featured.has(repo.name))
  .sort((a, b) => new Date(b.pushed_at ?? 0) - new Date(a.pushed_at ?? 0))
  .slice(0, 20)
  .map(repo => `| [${repo.name}](${repo.html_url}) | ${repo.language ? `\`${repo.language}\`` : '—'} | ${(repo.description ?? '—').replaceAll('|', '\\|')} | ${repo.pushed_at?.slice(0, 7) ?? '—'} |`)
  .join('\n');
await mkdir('work', { recursive: true });
await writeFile('work/repository-table.md', `| repository | language | description | last push |\n| --- | --- | --- | --- |\n${rows}\n`);
