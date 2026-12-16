# Free compute, AI video and voice options (research 2026-12-15)

Owner asked (21:13 CT): find free websites, APIs or AI like Modal. Checked current pricing pages and 2026 write-ups. No sign-ups were made.

## Ranked picks per need

### Geary Town 3D render (Blender, GPU)
1. **Keep Modal Starter (best).** $30 free credit every month on the Starter plan; L4 is $0.000206/s ([Modal pricing](https://modal.com/pricing)). With the GPU-only fix an episode costs about $2.60, so about 11 episodes a month free. Credit resets Jan 1. Nothing to sign up.
2. **Kaggle (free, slower).** T4/P100-class GPUs, 12 h sessions, about 30 GPU h/week commonly reported ([gpuperhour, Sep 2026](https://gpuperhour.com/blog/free-cloud-gpus-and-credits)). We already run Kaggle kernels from GitHub. Good backup when Modal credit runs low; one episode would take several hours on one T4.
3. **SheepIt render farm (free, slow, needs points).** Free distributed Blender farm; you earn points by letting your computer render others' frames; Cycles/EEVEE only; waits from minutes to days; scene files go to volunteers ([SheepIt](https://www.sheepit-renderfarm.com), [guide](https://superrendersfarm.com/article/sheepit-render-farm-free-point-system-blender-users)). Our scenes are built by Python at render time, so they would first need baking into a .blend. Not worth it now.
- Not useful: Google Cloud trial ($300, but GPUs cannot be added during the trial), AWS/Azure trials, SageMaker Studio Lab (closed to new users) ([gpuperhour](https://gpuperhour.com/blog/free-cloud-gpus-and-credits)).
- Lightning AI free plan is now a one-time grant (up to 50 GPU h headline, cut from 80, storage 50 GB) ([usagepricing, Nov 2026](https://www.usagepricing.com/blueprint/activity/lightning-ai-2026-11-16-free-plan-gpu-hours-storage-cut)): one-off top-up, not monthly.
- Startup programs: Microsoft Founders Hub starts at $200 for any software startup with no funding needed ([Thunder Compute list, Dec 2026](https://www.thundercompute.com/blog/free-cloud-gpu-credits)); Modal also takes startup credit applications ([Modal pricing](https://modal.com/pricing)). Worth one application each later.

### How It Ticks render
1. **GitHub CPU (free, already built)** for CPU renders, plus **Modal** on its own account's $30/month when speed matters.
2. Kaggle as the free GPU backup (same as above).

### Eri-Doodles realistic monkey dance (Wan 2.2 Animate type motion transfer)
1. **Hugging Face ZeroGPU, $9/month PRO (near-free, strongest GPU).** Free accounts get 5 GPU-minutes/day, PRO 40 min/day, on half an RTX Pro 6000 Blackwell (48 GB); free accounts older than 30 days can host 2 ZeroGPU Spaces ([HF docs](https://huggingface.co/docs/hub/spaces-zerogpu)). 48 GB fits Wan 2.2 Animate 14B; community Wan2.2-Animate ZeroGPU Spaces exist. Free 5 min/day is too little for a 15 s dance.
2. **Kaggle (free, current try).** 16 GB T4 needs the 4-bit 14B model (12-16 GB) ([wan27 guide](https://www.wan27.org/blog/wan-2-2-animate-free-huggingface-spaces)); slow and fragile, which is what we are fighting now.
3. **Pay per clip if free fails:** fal.ai Wan 2.2 Animate Replace, $0.04/s at 480p to $0.08/s at 720p, tagged for commercial use ([fal](https://fal.ai/models/fal-ai/wan/v2.2-14b/animate/replace)); about $1 to $2 for a 15 s dance.
- Free websites with watermarks or no commercial use: Viggle free is about 5 videos/day with a watermark ([flowith](https://flowith.io/blog/viggle-ai-pricing-2026-free-vs-premium-credits)); Kling free is 66 credits/day, watermarked, personal use only ([aireiter](https://aireiter.com/blog/kling-ai-free-tier-2026)). Fine for tests, not for posting.
- Community HF Space for Wan Animate: no key, 5 s clips, about 720p, long queues ([wan27](https://www.wan27.org/blog/wan-2-2-animate-free-huggingface-spaces)).

### Tigrinya voice
1. **Naod's own voice (free, best, no flag risk).** Unchanged.
2. **Gemini TTS free tier:** now only about 10 requests/day on Gemini 3.8 Flash TTS, since Nov 3 ([Google AI forum](https://discuss.ai.google.dev/t/ai-studio-generate-speech-gemini-tts-11-3/198051.md)). That is roughly one short episode a day if each line is one request; usable for previews, tight for production.
3. **Edesy:** offers Tigrinya TTS, free trial with no card, then $0.07/min pay-as-you-go with commercial use allowed ([Edesy](https://edesy.in/ai-voice/languages/tigrinya)). Not tested; quality unknown.
- Meta MMS stays non-commercial (tests only).

## Colab note
Google opened a Colab REST API and MCP endpoint for running GPU/TPU runtimes without a browser (Nov 17, 2026) ([AlphaSignal](https://alphasignal.ai/news/google-opens-colab-s-gpu-and-tpu-power-to-ai-agents-without-a-browser)). Free accounts can't request paid-only accelerators, and free runtimes forbid remote control and using multiple accounts to dodge limits; limits are not published and fluctuate ([Colab FAQ](https://research.google.com/colaboratory/faq.html)). Possible free T4 backup via API later; test before relying on it.

## Rules kept
No multiple accounts to stack free tiers (Colab forbids it). Free AI video outputs with watermarks or personal-use-only terms are for tests, never for posting.
