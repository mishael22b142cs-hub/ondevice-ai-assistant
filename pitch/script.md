# 3-Minute Pitch Script: On-Device AI for Campus

**Audience:** A university Vice Chancellor (works equally for an enterprise
CTO — swap "students/faculty" for "employees/customers" where noted).
**Format:** Talking-head or screen-share recording, ~3 minutes, 6 slides.
**How to record:** Read the script naturally, don't memorize it word for
word. Pause for a breath at each slide change. A phone propped up, or
screen recording with your face in a corner (OBS, Zoom "record self",
PowerPoint "Record Slide Show"), is enough.

---

## Slide 1 — Title (0:00–0:15)
**On screen:** "An AI assistant that never leaves your campus" + your name.

> "Good [morning/afternoon]. I want to show you something that answers
> every question a student has about the curriculum — accurately, and
> without a single byte of your data ever leaving this laptop."

## Slide 2 — The problem (0:15–0:40)
**On screen:** Screenshot of a confusing 157-page curriculum PDF.

> "Right now, if a student or faculty member wants to know 'how many
> credits is Machine Learning worth' or 'what's the passing criteria for
> a lab course,' they're digging through a 157-page PDF. Multiply that by
> every policy document, every syllabus, every handbook on campus — that's
> thousands of hours lost every semester to document search."

## Slide 3 — The demo (0:40–1:40) — **this is the core of the pitch**
**On screen:** Screen recording of the assistant answering 2 real
questions, with the page citation visible each time. On this hardware
each answer genuinely takes roughly a minute to generate (see Slide 5) —
**speed up that waiting portion in your video editor** (2-4x) rather than
sitting in silence on camera; keep the question and the final answer at
normal speed so it's clearly real and not faked.

> "So I built a QA assistant that reads the official AICTE curriculum
> document and answers questions directly — watch. [Ask: 'What is the
> total credit count for the program?'] It says 163 — and right here, it
> tells you that came from page 15. [Ask one more, e.g. a question NOT in
> the document.] And when the answer isn't actually in the document, it
> tells you that too, instead of making something up. That's the part
> most AI demos skip — knowing what it doesn't know."

## Slide 4 — Why on-device, not an API (1:40–2:20)
**On screen:** Simple diagram — Cloud API (data leaves campus, arrow to
outside servers, $ per query) vs. On-device (data stays inside a box
labeled "your laptop / your server").

> "Here's the part that matters to you specifically. This entire thing —
> the language model, the search, the answers — runs on a single laptop.
> No OpenAI key, no cloud bill, no student question ever leaves your
> network. Under India's Digital Personal Data Protection Act, and under
> any data-residency policy your board already has, that's not a nice-to-
> have — that's the difference between 'we can deploy this tomorrow' and
> 'legal needs six months to review a vendor contract.' And it keeps
> working during a power-cut-induced internet outage, during exam season
> traffic spikes, anywhere — because there's no 'the API is down.'"

*(Enterprise CTO variant: replace "student question" with "customer /
employee query," and "board data-residency policy" with "your compliance
and SOC2 obligations.")*

## Slide 5 — What it cost to build, what it costs to run (2:20–2:45)
**On screen:** One line of numbers: model size, response time, memory
used, accuracy, cost per query ("$0 — it's your hardware").

> "This runs a 1.5-billion-parameter open model — small enough to fit in
> under 4GB of RAM — on an ordinary laptop CPU, no GPU required. It's
> slower than a cloud API — typically around a minute per answer on this
> hardware, sometimes less — that's the honest tradeoff for keeping every
> byte on-site, and it gets faster on better hardware or a smaller model.
> I measured it on 25 test questions: 80% accuracy, and it fabricated an
> answer only 20% of the time — and I can show you exactly which
> questions it got wrong. No subscription, no per-query fee — the only
> cost is the laptop it's already running on."

## Slide 6 — The ask (2:45–3:00)
**On screen:** "Pilot: one document, one department, 30 days."

> "I'm not asking you to replace your IT systems. I'm asking for one
> pilot: pick one department, one handbook, thirty days, and let's see
> how many hours it saves. If it works here, it works for every document
> on this campus. Thank you."

---

## Delivery notes
- The demo block (Slide 3) is the one part you should actually run with
  the live assistant — record it for real, don't fake it. A genuine
  "it doesn't know and says so" moment is more convincing than any slide.
  Because each real answer takes close to a minute on ordinary CPU
  hardware, record the full unedited exchange and then speed up (not cut)
  the waiting portion so the timeline in Slide 3 still works — don't
  pretend it answered instantly.
- Slide 5's numbers (80% accuracy, 20% hallucination, ~77s typical
  response time) are the real measured results in `eval/README.md`. If
  you re-run the evaluation on different hardware, re-check these before
  recording — don't quote numbers from a machine you didn't test on.
- Keep total time to ~3:00; VCs and CTOs lose patience past that.
