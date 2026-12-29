# Publishing: originality and the pre-public gate

- Every public skill is written from scratch in generic words. Never copy client or employer specifics, names,
  emails, phone numbers, ids, personal paths or secrets.
- Never relicense a third-party skill as your own. Keep its licence and NOTICE.
- Gate before anything goes public:
  1. a secret scanner over the whole history
  2. a names, emails and paths grep, proved with a planted canary that must match (on BSD grep, `grep "a\|b"`
     matches nothing and exits quietly: use `grep -E` or a script)
  3. one independent reviewer who did not write it
- Public wording comes from the live product's own words, never from paraphrased vision.
