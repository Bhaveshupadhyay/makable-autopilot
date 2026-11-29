# makable-autopilot

Runs a YouTube Shorts channel on its own, one video a day, with nobody approving anything. Every morning:

1. A **Cloudflare Worker** (`worker/`) starts the **Daily Short** workflow on time. GitHub's own cron can run an
   hour late or skip a day.
2. The workflow checks out the channel's **private repo**: its bank of scripts, its lessons, its characters, its
   voice and music, and every earlier run's text.
3. It fetches the YouTube numbers of every video it posted.
4. **Claude Code** runs the `autopilot` skill (`skills/autopilot/`) with the
   [makable-shorts](https://github.com/Bhaveshupadhyay/makable-ai-video) plugin. It reviews the videos that have
   numbers and updates the channel's `lessons.md`. Then it takes the next script from the bank, improves its hook,
   pacing and ending with the lessons (never its story or facts), makes the animated Short, checks every still and
   clip, and writes a verdict.
5. If the verdict says the video passed, the workflow uploads it to YouTube, private until **20:00** (India), when
   YouTube publishes it. If not, nothing is posted, and the script goes back to the bank for another day.
6. The run's text goes back to the channel's repo, the video and stills go to Cloudflare R2, and you get a message
   on ntfy.

```
Cloudflare cron 06:00 ─► Daily Short workflow (this repo, public)
                           ├─ checks out the channel (private): scripts/, lessons, cast/, voice, music, runs/
                           ├─ makable-shorts insights: the numbers of every posted video
                           ├─ Claude Code + autopilot skill ─► .makable-shorts/autopilot.json (the verdict)
                           ├─ makable-shorts upload --at 20:00 (only if it passed)
                           └─ commits the run back to the channel, media to R2, ntfy message
```

## The bank of scripts

`scripts/index.json` in the channel's repo lists every script, with its status (`unused`, `in-progress`, `used`,
`skipped`) and its tags (`deity`, `kind`, `hook`, `ending`). The tags are spread across the bank on purpose, so the
numbers can say which kind of hook or story does better. `bin/bank` manages it:

```sh
python3 bin/bank --channel ../devotional-shorts status   # how many of each, and what's next
python3 bin/bank --channel ../devotional-shorts tally    # each tag's videos and their median numbers
```

## Setting up a channel

The channel's private repo needs:

```
channel.md                   the look, the voice, the rules (captions, resolution, language, skin colours, ...)
scripts/index.json           the bank, and scripts/NNN-<slug>.md, one per script
.makable-shorts/lessons.md   what the numbers taught (it can start empty)
history.md                   one line a day (it can start empty)
cast/<name>.png              character sheets to reuse (optional)
voice.wav                    the narrator's voice sample, which OmniVoice clones
music.mp3                    the channel's music, with no YouTube Content ID
```

Then, in this repo's settings (Secrets and variables, Actions), set what the top of
`.github/workflows/daily.yml` lists: the channel's repo and a token for it, the Claude Code token, the Modal keys
for H3 and OmniVoice, Google Cloud for the images, and the channel's YouTube sign-in.

**YouTube.** `makable-shorts connect youtube` on your own machine, signed in as the channel, then put the
`refresh_token` from `SHORTS_HOME/accounts/youtube.json` in `YOUTUBE_REFRESH_TOKEN`. Two things stop it running
alone until they're done:

- While your Google OAuth app is in **Testing**, its sign-in runs out every 7 days. Publish it (Google Auth
  Platform, Audience). That needs a privacy-policy page at a real address.
- YouTube keeps every video uploaded from an API project it hasn't **audited** private, even one scheduled to
  publish. Apply for the audit (YouTube API Services, the audit and quota extension form). Until it passes, publish
  each day's video by hand in YouTube Studio.

**The Worker.** With a Cloudflare account:

```sh
cd worker
npm install
npx wrangler secret put GITHUB_TOKEN   # fine-grained: Actions read and write, on this repo only
npx wrangler deploy
```

Its cron is in `wrangler.jsonc` (in UTC: `30 0 * * *` is 06:00 in India). Set the repository variable `PAUSED` to
`true` to stop the daily runs without touching the Worker.

## What it costs

About $3 a video at 480p: about $1.40 of images (Nano Banana 2.1), $1.50 of H3 on Modal, and a few cents of
OmniVoice. It drops to about $2.20 once the characters are reused. Claude Code runs on your subscription. The
`BUDGET` variable (5 dollars) caps a day.

## Tests

```sh
python3 -m pytest tests
cd worker && npx tsc -p .
```
