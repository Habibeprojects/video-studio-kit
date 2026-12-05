# Prompt vault: image and video references

Source: Telegram channel NPC, post 1772 (2 Dec 2026), "The Image & Video Prompt Vault".
Pulled and checked 3 Dec 2026. 17 links: 14 sites, 3 GitHub repos.

**Now a skill: `prompt-vault`** (`elhabib OS/library/prompt-vault`, linked in `~/.claude/skills`). It holds its own
copy of the 3 repos and a search script: `python3 ~/.claude/skills/prompt-vault/scripts/vault.py search <words>`.
The `repos/` copy below is the first download (3 Dec 2026) and duplicates it.

What it is: libraries of AI image and video results with the prompt that made them.
What it is not: website templates or UI design. For web design references use Refero
(`refero-design-inspiration` skill).

## How to use it against AI slop

1. Pick a result whose look you want (light, lens, framing, texture, layout).
2. Check the model it was made with. Prefer Nano Banana / Veo examples: that is what Google Flow runs.
3. Copy only the craft part of the prompt (camera, light, film stock, composition, typography rules).
4. Swap in the real subject: the client's real place, product or photo. Never a generated
   place shown as real.
5. Skip prompts that copy a real person's face or name (some galleries have celebrity prompts).
6. Generate in Flow, then judge against the reference, not against "looks fine".

## Best fit for the studio

| Need | Go to |
|---|---|
| Flow images from your own photo or product | Nano Banana Collection, OpenNana (Nano Banana filter) |
| Ad posters, product shots, infographics with text | Canghe, ZeroLu GPT Image, MeiGen |
| Video: camera moves, vlogs, commercials | GoodCase (stability ranking), Seedance archive, Runway camera terms |
| Realistic portraits, light and texture | Alex · Selin, PromptHero |
| How to write the prompt itself | Google's image-prompting guide (same family as Flow) |

## Websites

| # | Name | Link | Checked | Notes |
|---|---|---|---|---|
| 1 | MeiGen | https://www.meigen.ai/ | Live (Chrome) | Free gallery, filters: GPT Image, Seedance, Nano Banana, Midjourney. Copy without login. Good start. |
| 2 | YouMind | https://youmind.com/prompts | Live | Search by model, style, project; themed collections. Good start. |
| 3 | Canghe | https://gpt-image2.canghe.ai/ | Live | GPT Image 2 gallery: posters, ads, UI, infographics, branding. Study layout + typography prompts. |
| 4 | Cyberbara | https://cyberbara.com/zh/gpt-image-prompt-library | Live | Gallery view of the ZeroLu GPT Image repo (Chinese page). Some prompts are "reconstructed". |
| 5 | PromptHero | https://prompthero.com/ | Live | Community examples, all models: photo, illustration, architecture, fashion. |
| 6 | OpenNana | https://opennana.com/awesome-prompt-gallery | Live | Image + video gallery, model filters, bilingual. Use the "Free prompts" filter. |
| 7 | Danqing / AI Art Gallery | https://aiartg.github.io/ | Live | One creator's archive: portraits, fashion, Chinese fantasy, video. Good for studying one consistent style. |
| 8 | Alex · Selin | https://www.alexselin.com/works/#prompt | Live | Realistic portrait sets. Use the "With prompt" filter. |
| 9 | GoodCase | https://goodcase.ai/ | Live (Chrome) | AI video cases with a stability ranking (how often a prompt re-runs well across models). Chinese UI. |
| 10 | Midjourney Explore | https://www.midjourney.com/explore | Not opened (bot wall) | For Midjourney members only. |
| 11 | Lexica | https://lexica.art/ | Live | Search with seed, guidance, size. Mostly older Stable Diffusion work. |
| 12 | Civitai Images | https://civitai.com/images | Live | Find the models and LoRAs behind images. Advanced; mixed content, filter carefully. |
| 13 | Google image-prompting guide | https://blog.google/products-and-platforms/products/gemini/image-generation-prompting-tips | Live | How to describe and edit images for Gemini / Nano Banana. Read first. |
| 14 | Runway camera terms | https://help.runwayml.com/hc/en-us/articles/47313504791059-Camera-Terms-Prompts-Examples | Not opened (bot wall) | Camera terms paired with prompts and footage. Useful for Flow video moves. |

## GitHub repos (all MIT, all updated 2 Dec 2026)

| Repo | Stars | What |
|---|---|---|
| https://github.com/ZeroLu/awesome-nanobanana-pro | 10,428 | Nano Banana Pro / Nano Banana 2 prompts: reference-based portraits, product shots, photo edits, layouts. Closest match to Flow. |
| https://github.com/LearnPrompt/awesome-seedance | 2,742 | Seedance 2.5 / 2.0 video library: 1,000+ cases traced to source posts, 490+ cross-model reruns, 27 templates, synced daily from GoodCase. |
| https://github.com/ZeroLu/awesome-gpt-image | 2,314 | GPT Image 2 / 2.5 prompts from top X creators: realism, typography, character consistency, editing. |

Repos read fine in the browser; no install needed.

## Local copies (offline search)

Downloaded 3 Dec 2026 into `repos/` as tarballs (the Mac sandbox blocks `git clone`, so there's no git
history). `repos/` is git-ignored.

| Folder | Size | What to open |
|---|---|---|
| `repos/awesome-nanobanana-pro` | 0.7 MB | `README.md`: 72 prompt entries with example images in `assets/` |
| `repos/awesome-gpt-image` | 7.9 MB | `README.md` (also fr, es and more): 76 prompt entries |
| `repos/awesome-seedance` | 31 MB | `data/cases.json`: 1,128 video cases with `promptFull`, `stabilityScore`, `models`, `tags`, `sourceUrl`; `docs/gallery-*.md` to read them |

Do not run anything inside `repos/` (their `scripts/`, `package.json` and the Seedance
`agents/skills`). It's reference text only; review a skill before copying it anywhere.

Search examples:

```bash
grep -n -i "golden hour" repos/*/README.md
```

```bash
python3 -I -c "import json;c=json.load(open('repos/awesome-seedance/data/cases.json'))['cases'];r=sorted([x for x in c if 'drone' in (x.get('promptFull') or '').lower()],key=lambda x:-(x.get('stabilityScore') or 0));[print(x.get('stabilityScore'),x['titleEn'],x['goodcaseUrl']) for x in r[:10]]"
```

Refresh (from this folder):

```bash
for r in ZeroLu/awesome-nanobanana-pro ZeroLu/awesome-gpt-image LearnPrompt/awesome-seedance; do n=${r#*/}; rm -rf "repos/$n"; mkdir -p "repos/$n"; curl -sL "https://codeload.github.com/$r/tar.gz/refs/heads/main" | tar -xz -C "repos/$n" --strip-components 1; done
```
