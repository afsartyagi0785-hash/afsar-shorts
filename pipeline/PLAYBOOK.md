# Daily Short — playbook

One new ~55–60 s (about 1 minute) psychology documentary Short per day, made fully in the cloud and posted to the YouTube channel connected in Uplika. Never use the user's computer, the device bridge or any browser.

## Style (keep it the same every day)
- **Audience:** USA. American English narration and on-screen text.
- **Topic:** psychology, relationships, emotions, human behavior. It must rest on 2–3 real, peer-reviewed studies that you find and verify with web search in this run. Check `pipeline/topics.md` and never repeat a topic.
- **Script:** 12–15 short lines, about 140–155 words, so the video lands at 55–60 seconds. Line 1 is the hook, a concrete scene from a study ("Scientists showed…"). Then explain the findings simply, add one practical takeaway, and end on an emotional line. Avoid medical or drug advice.
- **Visual style (chosen by Afsar): Pursuit of Wonder × Academy of Ideas.** Dark, cinematic, painterly and calm. Use the procedural scenes in `pipeline/lib/scenes.py` (`snow`, `candle`, `ice`, `sea`, `stars`, `sunrise`) with a slow camera, fog, film grain and vignette. Add new scenes in the same painterly way when a topic needs them (rain on a window, a forest at dawn, an empty road at night…). No stock footage, no downloaded images, no AI people, no cartoons or flat clip-art shapes.
  - Typography: elegant serif (Crimson Text). Captions show the chunk at 55% opacity with the spoken word in full white, as in `template/render_cinematic.py`. Use one big serif title word or line per key moment.
  - Research: at most 1–2 paper cards per video (`R.build_card`/`R.draw_card`), each quoting the **exact** words of its source (one quote per source, under 15 words), plus a small italic source line. Simple, calm data graphics only when they make the finding clearer.
  - The template to copy is `template/render_cinematic.py`, with `template/vo_calm.py` (af_heart, speed 0.92) and `template/audio_calm.py` (slow piano and pads, no drums, no SFX).
- **Audio:** voiceover plus background music only. **No sound effects.** Use `template/audio.py` and set `DUR` to the video length.
- **Format:** 1080×1920, 30 fps, final loudness `loudnorm=I=-14:TP=-1.5`, file under 90 MB (crf 20–23).

## Must NOT feel like AI slop (Afsar's rule)
- One clear idea per video, told as a story: a study scene, then the twist, then what it means for you. No listicles, no "Did you know…" openers, no "In this video…".
- Specific beats vague: name the university, the year and the number, and show the real paper on screen.
- No filler or cliché words (see voice.md), no emoji-stuffed titles, no hashtag walls in the title.
- Natural pacing: vary the line length and leave real pauses before key lines. Cut visuals on the speech beats, not on a fixed timer.
- Every visual means something (a paper, a chart, a key word). Nothing random or decorative-only.
- **Audio:** voiceover and music only. Never add sound effects.

## Every video must look different (Afsar's rule; YouTube flags mass-produced look-alikes)
Read the last 6 entries of `pipeline/topics.md`. Each entry records the look used. Do NOT reuse the same combination. Vary all of these:
- **Scenes:** build at least 2 NEW scenes for each video (e.g. rain on glass, dawn forest, empty night road, ocean waves, autumn leaves, a city at night in bokeh, desert dunes, a lighthouse, clouds from above, a burning fireplace). Reuse at most 2 existing ones, and never open with the same scene as the previous video.
- **Palette:** rotate between cold blue, warm amber, deep violet, green-teal, rose-dusk and monochrome-silver. Never use the same main palette twice in a row.
- **Opening:** rotate the hook type: a study scene, a question, a bold claim, "imagine…", or a number. Score it with hookscore.py.
- **Structure:** rotate between one-study deep dive, two-study contrast, myth vs. science, and a story with a twist.
- **Text layout:** change the title-word position and size, how cards enter, and the caption position (lower-middle or center), within the serif brand.
- **Voice (Afsar's order):** the narrator's gender follows F, M, M, F, F, M, M, F… Counting starts with the 2026-12-14 nostalgia video (F), so the NEXT video is M. Rule: check the last two logged voices. If they are the same gender, switch. If they are different, keep the last one's gender. Never reuse the previous voice of that gender. Avoid the low-quality Kokoro voices on their own (am_echo, am_eric, am_liam, am_onyx, af_nova, af_sky, af_river, af_jessica). For new voices, blend good ones with pipeline/lib/tts.py, e.g. 'af_bella:0.5+af_nicole:0.5' or 'am_fenrir:0.5+am_puck:0.5', or use British voices (bf_emma, bm_george; these switch to en-gb automatically). Log the exact voice string. Speed 0.9–1.0. Any person or silhouette in the visuals matches the narrator's gender.
- **Music:** vary key, tempo and instrument (piano, strings pad, music box, soft synth). Still no sound effects.
- Log the look in topics.md: `look: scenes=…, palette=…, hook=…, structure=…, voice=<name> (F/M), music=…`

## Scene libraries
`scenes4.py` (Dec 21-23 batch) adds kitchen_night, dinner_table, scanner_room, aurora, two_chairs, winter_field, sofa_lamp, park_bench, gift_table, shop_window, rooftop_dawn, fireworks, palettes gold/crimson, and overlays aurora_anim, fireworks_anim, scan_pulse. Import it after scenes2/scenes3. Check topics.md `look:` lines before reusing any scene.

## Posting schedule (Afsar, 2026-12-15)
Two Shorts a day, with a long gap between them: 07:30 IST (9:00 PM New York, previous US day) and 18:30 IST (8:00 AM New York). No more 04:30 or 23:00 IST slots. On YouTube set privacyStatus private + publishAt at the slot (EST is -05:00 until March 8, 2027). Long videos go out around 19:30 IST (9:00 AM New York).

## Batch template (fastest way to make many Shorts)
`pipeline/template/gen.py SPEC.py vo|music|still t..|shots|mux out.mp4` renders a Short from a small spec (LINES, VOICE, SPEED, MUSIC, STYLE, SHOTS, BEATS). See `pipeline/batches/dec24-31/specs.py` for 16 worked examples. `scenes5.py` adds christmas_tree, frozen_pond, cabin_view, mantel_candles, clock_midnight, champagne, reading_nook, balloons_dawn, bus_stop_rain, mirror_room.

## Setup (fresh session)
```
pip install kokoro-onnx soundfile cairocffi --break-system-packages
mkdir -p work/tts && cd work
curl -sSL -o tts/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sSL -o tts/voices-v1.0.bin  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```
Work inside `work/`; it is git-ignored, so never commit it. The fonts (Inter, Crimson Text) are in the base image.

## YouTube skills (installed in `.claude/skills/`)
The `yt-*` skills come from Jake Schincariol's MIT "youtube-agent-skill". Before you use them, copy `pipeline/voice.md` to `~/.claude/youtube/voice.md`. Their "ship it, or change it?" gate is already answered: Afsar has asked for automatic daily posting, so don't wait for him.
- **Find what's working (yt-viral):** YouTube can't be reached from the shell, so `yt-dlp` won't work. Collect data with Uplika `search_youtube_videos` instead: 3–4 queries in the niche (e.g. "relationship psychology", "attachment style", "why breakups hurt", "psychology facts love"), `country: "US"`, `format: "shorts"`, `period: "1m"`, `max: 25`. Rank the videos by Uplika's views-to-subscribers ratio as a stand-in for yt-viral's multiple over the channel median, and name the hook formula each top title uses (from `.claude/skills/yt-script/hooks.json`). Choose today's angle from what is over-performing, then back it with real studies.
- **Hook (yt-script):** write 5 opening lines against the 21 formulas, score them with `python3 .claude/skills/yt-script/hookscore.py hooks.txt`, and use the highest-scoring one that stays factually accurate.
- **Title (yt-package):** lint 2–3 title options with `python3 .claude/skills/yt-package/title.py --title "…" --thumb "…"` and pick the best one that passes.
- **Description and tags (yt-seo):** write the description and tags with the yt-seo skill's guidance, and keep the sources list.

## Steps
1. Research: run the yt-viral step above, then find and verify the studies with web search. Verify every number, name, year and quote.
2. Copy `template/vo.py` into `work/`, write the new `LINES`, and run it. This writes `vo.wav` and `timings.json` (voice `af_heart`, speed 1.0).
3. Copy `template/render_short.py` and rewrite `SH` (one shot per line or pair of lines), `accent()` and `overlays()` for the new topic. Keep the caption code. Render 8–10 stills, look at them in a contact sheet and fix problems, then render the shots (`seq 0 N | xargs -P2 …`).
4. Copy `template/audio.py`, set `DUR`, and run it to make `mix.wav`. Mux the video with the mix, applying loudnorm.
5. **Upload:** copy the video to `videos/<slug>.mp4`, commit, push, and call Uplika `media_from_url` with
   `https://raw.githubusercontent.com/afsartyagi0785-hash/afsar-shorts/main/videos/<slug>.mp4`
6. **Publish** with Uplika `publish`:
   - `accountIds: ["conn_d5f0ddf425b83a6e"]` (run `list_accounts` first to make sure it is still active)
   - `options.youtube`: `title` (≤100 chars, ends with `#shorts`), `privacyStatus: "public"`, `defaultLanguage: "en-US"`, `madeForKids: false`, `tags`
   - `content`: 1–2 line summary, a "Sources:" list (authors, journal, year), `Narration: AI voice.`, 3–4 hashtags
   - Post at the run's slot time with `scheduledAt` (the slot is given in the scheduled task's prompt). If the slot is less than 15 minutes away, publish now with `wait: true` instead.
7. **Clean up:** remove the video from the repo and squash the history so the repo stays small. Make an orphan commit of the tree without `videos/`, then `git push --force origin main`.
8. **Log:** append `date | title | YouTube link | studies` to `pipeline/topics.md`, then commit and push.
9. **Report** to the user with `SendUserMessage`, in Hindi (Devanagari), in 2–3 lines: the title and the YouTube link. If any step failed, say plainly in Hindi what failed. Never claim a post that didn't happen.
