<picture>
  <source media="(prefers-color-scheme: dark)" srcset="name-dark.gif" />
  <img src="name-light.gif" width="100%" alt="Sathvik Parangi, emerging from noise like an image from a diffusion model" />
</picture>

I train models, then try to find out where they break. Mostly diffusion world models, LLM security and brain signals, and I'm looking for an AI/ML internship.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="activity-dark.svg" />
    <img src="activity-light.svg" width="410" alt="Contributions, commits, merged pull requests and streak" />
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="languages-dark.svg" />
    <img src="languages-light.svg" width="410" alt="Code by language" />
  </picture>
</p>

## Skills

| Area | What I use |
|---|---|
| **Deep learning** | PyTorch, diffusion models, transformers, CNNs |
| **Evaluation** | Held-out tests, ablations, significance testing, custom metrics |
| **AI security** | Prompt injection, agent defences, YARA rules |
| **Data** | NumPy, SciPy, scikit-learn, EEG signal processing |
| **Web** | Flask, Streamlit, three.js |
| **Tools** | Git, Docker, SQLite, PostgreSQL, Ollama |

## Projects

### [Neural Maze](https://github.com/sathvikparangi907-web/neural-maze)

A 10.6M-parameter diffusion model that learns to be a first-person game, frame by frame. Over 500 frames on its own output, **89% of frames look like a real view, but only 12% show the right place.** PSNR and LPIPS could not separate it from a plain U-Net, so I built two metrics that split "looks real" from "is correct".

### [InboxHeist](https://github.com/sathvikparangi907-web/inboxheist)

Prompt injection against an email agent, with an attacker that rewrites itself when it fails. Plain policy rules **halved successful attacks (30/40 to 15/40 runs, 8 held-out attacks)** at no cost to normal tasks. None of the defences stopped adaptive attacks that make the agent mislead its user: 10/10 got through every time.

### [Neural Decoder](https://github.com/sathvikparangi907-web/neural-decoder-eeg-motor-imagery)

Decoding imagined movement from the EEG of people the model has never seen. **3,924 parameters reach 53.6% on four classes, a tie with EEGNet**, and a version five times larger does no better. The gap between people is not a capacity problem. Team project, with a [3D walkthrough](https://sathvikparangi907-web.github.io/neural-decoder-eeg-motor-imagery/).

### [Skill Gap Analyzer](https://github.com/sathvikparangi907-web/skill-gap-analyzer)

The distance to a job, drawn as a suspension bridge in three.js. Skills you have become road, missing ones stay open, and each gap leads to a course. No account needed.

### [Mirraura](https://github.com/Kirthan-Choudhary-A/Mirraura)

A honeypot that runs untrusted files in an isolated container and explains its verdict. Merged: [similarity triage](https://github.com/Kirthan-Choudhary-A/Mirraura/pull/7), [a reviewed sample corpus](https://github.com/Kirthan-Choudhary-A/Mirraura/pull/8), [YARA rules](https://github.com/Kirthan-Choudhary-A/Mirraura/pull/9) and [verdict explanations](https://github.com/Kirthan-Choudhary-A/Mirraura/pull/10).
