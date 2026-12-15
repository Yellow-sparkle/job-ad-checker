![tests](https://github.com/Yellow-sparkle/job-ad-checker/actions/workflows/tests.yml/badge.svg)

# Job Ad Checker

**Paste a job ad or recruiter message and get a calm verdict (No red flags found, Be careful, or Skip) in under a minute, with every warning sign quoted from the ad itself.**

**[Try the demo](https://yellow-sparkle.github.io/job-ad-checker/)**: three sample ads with saved results from real checks. Nothing you type is sent anywhere.

![Job Ad Checker screenshot](docs/screenshot.png)

*"It's not you, it's the ad."*

## Why it exists

Job seekers lose evenings to ghost jobs (ads for roles that don't really exist) and lose money or their identity to job scams. Job Ad Checker reads an ad, a LinkedIn, WhatsApp or Telegram recruiter message, or an offer letter, and tells you whether to go ahead, be careful, or skip it, and why.

## How it works

```mermaid
flowchart LR
  A[Paste ad] --> B[Redact personal data]
  B --> C[Rules decide the verdict]
  B --> D[AI adds quoted evidence]
  C --> E[Verdict]
  D --> E
```

- **The verdict is set by fixed rules, not by the AI.** Any sure sign of a scam gives Skip. A strong sign gives at least Be careful. Two weak signs give Be careful.
- **The AI can only add warnings it can back with a quote from the ad.** If the quoted line isn't in the text, the warning is dropped, so it can't invent reasons.
- **Some checks don't use the AI at all,** such as chat-app contact, gift cards and crypto payment, a free email address for a named company, a sender address that doesn't match the company named, and link shorteners. A line hidden in the ad to fool AI tools can't switch them off.
- **Nothing is saved.** No database, no log of what you paste, no cookies, no accounts. Emails, phone numbers and personal links are removed before the text is sent to the AI.

## Results

All numbers are the **worst of 3 runs**, because AI answers can change from run to run.

| Test | Scams caught | False alarms (a normal ad marked Skip) | Notes |
|---|---|---|---|
| Real ads, batch 1 (58 ads) | 17 of 17 | 0 of 41 | Rules tuned on this batch |
| Real ads, batch 2 (25 ads, unseen) | 8 of 10 | 0 of 15 | First run, before any fix |
| Real ads, batch 3 (23 ads, 21 counted, unseen) | 8 of 13 | 0 of 8 | First run, before any fix. App version app-0.3.3. 2 ads I was unsure about are not counted |
| Real ads, batch 4 (18 ads) | 9 of 9 | 0 of 9 | Run on app-0.3.4, which has fixes made after batch 3. 4 of the 9 scams in the worst run (3 in the other two) got Be careful where I had labelled Skip (still warned, not missed) |
| Golden set v0.15 (65 made-up ads) | 29 of 29 | 0 of 31 | All 65 verdicts accepted |
| Golden set v0.16 (70 made-up ads) | 33 of 33 | 0 of 30 | Run on app-0.3.5 (rules-2026-12-15) after the talent-pool rule, 3 runs with the same result and 0 failed calls; all 70 verdicts accepted. One check in run 1 cost 1.23 cents, above the 1 cent target. Counted by `eval/score_runs.py`, which counts every scam, so the totals are not directly comparable with the v0.15 row |

**0 false alarms on 73 normal real ads** across all four batches.

**After the talent-pool rule (15 Dec, one run of each batch, not worst of 3).** Talent-pool wording alone, with a named employer and a posting age under 30 days or unknown, now gives a note and "No red flags found". It stays "Be careful" if anything else fires or the ad is 30+ days old. On batch 1 all 62 verdicts were the same as before. On batch 2 three normal ads that had been warned (RB20, RB24, RB25) now get "No red flags found", and no scam lost its warning. RB04 and RB09 also differ from the first batch 2 runs, but that comes from the earlier fixes above, not this rule. The offline tests cover the case where a fake brand name is added to a talent-pool scam. On golden set v0.16 (70 made-up ads: the 65 plus 5 made-up fake-brand talent-pool scams), 3 runs gave the same result: 0 of 33 scams missed and 0 of 30 false alarms. The fake-brand cases got Skip or Be careful, never "No red flags found", and the 64-day-old talent-pool ad stays Be careful.

**What went wrong, and what I changed.** Batch 2 was a fair test: the app wasn't changed before it ran. It missed 2 scams:

- **RB04**, a cruise-ship job that wrote its Gmail address without the "@" so filters couldn't read it. Fix: a new check for disguised email addresses.
- **RB09**, a cold message offering a paid moderator role on an NFT game. Fix: a new check for cold crypto, NFT or Web3 job offers that mention no interview.

Both now get Be careful in all 3 runs, and nothing changed on batch 1 or the golden set.

**Honest caveats**

- **Batch 3 was a bad result and I'm showing it as it was.** The app was unchanged before it ran, and it missed 5 of 13 scams, the same 5 in all 3 runs (RC05 should have been Skip, and RC09, RC10, RC11 and RC14 Be careful; all five got No red flags found). No normal ad was marked Skip. Batch 4 ran later on app-0.3.4, which added a sender-address check and a free-email fix made after seeing batch 3's RC05 and RC09, so its better score is not a clean test of the same code.
- The rules were tuned after seeing batches 1 and 2, and batches 3 and 4 have now been seen too, so none of them is an unseen test any more. Another fresh batch is the next real check.
- The test ads and run files aren't published. The real ads can contain other people's names and contact details, and keeping the golden set private keeps it a fair test.
- Against free ChatGPT on the golden set (one ChatGPT run), the app got 100% of verdicts right and ChatGPT 93%. My original bar was "10 points better than ChatGPT", so that bar failed at 7 points.

Full tables: [batch 1 and golden set](eval/real-ads-final-results.md), [unseen batch 2](eval/unseen-v2-results.md). Batches 3 and 4 were scored with `eval/score_runs.py`; their full tables are not published yet.

Speed and cost, from the 3 runs of batches 3 and 4 (123 checks): median 2.0 seconds (batch 3) and 2.5 seconds (batch 4) of AI time per check, p90 3.9 and 4.1 seconds, mean cost 0.47 and 0.51 cents per check. The slowest check took 6.1 seconds. One batch 4 check cost 1.68 cents, above my 1 cent target, so the target holds on average but not for every check.

## Run it on your computer

There is no online version. You run it on your own computer with your own [Anthropic API key](https://console.anthropic.com/), so you pay for your own checks (about 1 to 2 cents each). You also need Python 3.10 or newer.

```bash
git clone https://github.com/Yellow-sparkle/job-ad-checker.git
cd job-ad-checker
pip3 install -r app/requirements.txt
export ANTHROPIC_API_KEY=your-key-here
python3 app/server.py
```

Then open http://localhost:8000. The page has three "Try a sample ad" buttons (made-up ads) to see each verdict. Press Ctrl+C in the terminal to stop it.

Optional settings: `CHECKER_MODEL` (default `claude-sonnet-5-5`), `PORT` (default 8000), and spending caps `DAILY_AI_CHECKS` (default 200) and `SPEND_CAP_USD` (default 10). When a cap is reached, or the AI is unavailable, the app gives a clearly labelled rules-only result.

Offline tests (no key, no cost):

```bash
python3 -m unittest discover app/tests
```

To rebuild the demo page (`docs/index.html`) after changing the checker: run `python3 app/save_samples.py` once with your key (it checks the three sample ads for real, about 3 cents), then `python3 app/build_demo.py` (no key, no cost).

More detail: [app/README.md](app/README.md). Evaluation scripts: [eval/HOW-TO-RUN.md](eval/HOW-TO-RUN.md). Running a batch of real ads with per-check timing and cost logging, scoring, and Claude Code hooks: [eval/HOW-TO-RUN-ops-and-hooks.md](eval/HOW-TO-RUN-ops-and-hooks.md).

## Limits

- **English only.** It works on ads from any country, but only in English.
- **Not legal advice,** and not a guarantee. "No red flags found" means no known warning signs were found, not that a job is safe. If something feels wrong, trust that.
- Tested on 65 made-up ads and 124 real ads. A scam built in a new way can still get through.
- It runs only on your own computer, with your own Anthropic API key.
- The privacy page and terms in `legal/` are drafts for a possible future launch and are not in use.

## Product docs

This was my capstone project, and I'm a product manager, so the thinking is part of the work:

- [Product requirements (PRD)](docs/job-ad-checker-prd.pdf): the problem, the user (Mia), the core workflow, metrics and guardrails.
