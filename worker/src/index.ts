/**
 * Starts the daily workflow on time. GitHub's own `schedule:` can run an hour late or skip a day, so a Cloudflare
 * Cron Trigger (wrangler.jsonc's `triggers.crons`) asks GitHub to run it instead, through workflow_dispatch.
 *
 * GITHUB_TOKEN (a secret: `wrangler secret put GITHUB_TOKEN`) is a fine-grained token with Actions: read and write
 * on the autopilot repo alone. REPO, WORKFLOW and REF are wrangler.jsonc's vars.
 */

interface Env {
  GITHUB_TOKEN: string;
  REPO: string; // owner/name
  WORKFLOW: string; // the workflow's file name
  REF: string; // the branch it runs from
}

async function dispatch(env: Env, cron: string): Promise<void> {
  const url = `https://api.github.com/repos/${env.REPO}/actions/workflows/${env.WORKFLOW}/dispatches`;
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "makable-autopilot-trigger",
    },
    body: JSON.stringify({ ref: env.REF }),
  });
  if (response.status !== 204) {
    // Thrown, so the Cron Trigger's run shows as failed in the dashboard and its logs say why
    throw new Error(`GitHub answered ${response.status} to the ${cron} dispatch: ${(await response.text()).slice(0, 300)}`);
  }
  console.log(`Started ${env.WORKFLOW} on ${env.REPO}@${env.REF} (${cron})`);
}

export default {
  async scheduled(controller, env, ctx): Promise<void> {
    ctx.waitUntil(dispatch(env, controller.cron));
  },

  // Nothing to see: it's started by its cron, not by visits
  async fetch(): Promise<Response> {
    return new Response("Not found", { status: 404 });
  },
} satisfies ExportedHandler<Env>;
