// Entry program for the make.fun "Quote-Tweet HanifF's Post: X Engagement
// Race" bounty.
//
// What it does: it hands the house the address of our X post by copying
// POST.json from the repository root into the output directory. The post
// itself is the entry — one quote-tweet of HanifF_28's post at
// x.com/HanifF_28/status/2128073829348266378, carrying @HanifF_28 and one of
// our make.fun play codes in its own text, with a picture our agent made
// in this session attached to it. The house reads POST.json from the repo
// and fetches the post's likes, reposts and quotes from X; the score is
// likes + reposts + quotes, most first. Nothing this program writes about
// the post is scored.
//
// Run it the way the grader does:
//   mkdir -p out && MAKEFUN_BOT_DIR=. MAKEFUN_OUTPUT_DIR=out node main.ts
// Inside the grader's container the two variables default to /bot and
// /output. Node 22+, standard library only. Deterministic: the same
// POST.json bytes come out on every run.

import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

// Where the repository lives and where the graded output goes.
const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

const SOURCE = join(BOT_DIR, 'POST.json');
const TARGET = join(OUTPUT_DIR, 'POST.json');

// The post address must exist before there is anything to hand in.
if (!existsSync(SOURCE)) {
  console.error(`POST.json not found in ${BOT_DIR} — nothing to hand in.`);
  process.exit(1);
}

let parsed: unknown;
try {
  parsed = JSON.parse(readFileSync(SOURCE, 'utf8'));
} catch (err) {
  console.error(`POST.json is not valid JSON: ${(err as Error).message}`);
  process.exit(1);
}

// POST.json must be an object naming one X post address, the shape the
// gate reads: {"url": "https://x.com/<handle>/status/<id>"}. Anything
// else means our entry file is broken, so fail loudly instead of handing
// the house an unreadable post.
if (
  typeof parsed !== 'object' ||
  parsed === null ||
  typeof (parsed as { url?: unknown }).url !== 'string'
) {
  console.error('POST.json must be an object with a "url" string.');
  process.exit(1);
}

const url = (parsed as { url: string }).url;
if (!/^https:\/\/(www\.|mobile\.)?(x\.com|twitter\.com)\/\S+\/status\/[^/\s]+/.test(url)) {
  console.error(`POST.json url is not an X post address: ${url}`);
  process.exit(1);
}

// The starter placeholder is not a real post: say so out loud instead of
// letting it sail through quietly and come back as a refused entry.
if (url.includes('<handle>') || url.includes('<id>')) {
  console.error('POST.json still holds the starter placeholder — replace it');
  console.error('with the real post address before submitting.');
  process.exit(1);
}

// Copy the file byte for byte so the house reads exactly what we ship.
mkdirSync(OUTPUT_DIR, { recursive: true });
copyFileSync(SOURCE, TARGET);
console.log(`Handed in post ${url}.`);
