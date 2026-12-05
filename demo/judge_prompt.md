You are an experienced UX evaluator. Review a clickable prototype of a redesigned settings page in a note-taking app. Predict where its users will have problems.

## The users
People who write notes in the app every day. In the old design, every change applied at once.

## What the design changes
1. Changes no longer apply at once: a bar with **Save** and **Discard** appears at the bottom.
2. After saving, the way back to the notes is a small link at the bottom left, or the app name at the top left.

## The task the users were given
"Turn on dark mode, then go back to your notes."

## The screens (images attached, in this order)
- Screen 1: Main window (1200 x 760 px).
- Screen 2: Settings (1200 x 760 px).
- Screen 3: Changed (unsaved) (1200 x 760 px).
- Screen 4: Saved (1200 x 760 px).
- Screen 5: Notes in dark mode (1200 x 760 px).

## How to judge: Nielsen's 10 usability heuristics, interpreted for these users
1. **Visibility of system status**: the user always knows what state their changes are in (changed, saved, applied) and where they are.
2. **Match with the real world**: labels and menu items use the words these users would use for the task.
3. **User control and freedom**: easy to undo, revert and leave; a clear way to finish and return to their work.
4. **Consistency and standards**: consistent with the product's own conventions, with users' habits from the old design, and with common platform patterns. A change of convention needs a clear replacement.
5. **Error prevention**: hard to lose changes by accident or to leave in an unclear state.
6. **Recognition rather than recall**: the path to the goal and the way back are visible; no need to remember hidden steps.
7. **Flexibility and efficiency of use**: experts can be fast (search, shortcuts) without slowing down others.
8. **Aesthetic and minimalist design**: nothing irrelevant competes with the current task, and the important control for the task is easy to pick out.
9. **Help users recognise, diagnose and recover from errors**: if users go the wrong way (wrong menu item, wrong page), they can tell and recover quickly.
10. **Help and documentation**: help is available in context when needed.

Severity scale (Nielsen): 0 = not a problem, 1 = cosmetic, 2 = minor, 3 = major (important to fix), 4 = catastrophe (must fix before release).

## What to return
Return **only** a JSON object, with no other text, in exactly this shape:

```json
{
  "heuristics": [
    {"id": 1, "name": "Visibility of system status", "severity": 0,
     "issues": [{"screen": 1, "element": "…", "problem": "…", "fix": "…"}]}
  ],
  "top_problems": [
    {"rank": 1, "screen": 1, "element": "…", "problem": "…", "severity": 3, "fix": "…"}
  ],
  "predicted_clicks": [
    {"x": 0, "y": 0, "element": "…", "why": "…"}
  ],
  "predicted_outcomes": {
    "opened settings": 0,
    "turned on dark mode": 0,
    "saved": 0,
    "back in notes after saving": 0
  }
}
```
Rules:
- "heuristics" has all 10 entries, each with an overall severity from 0 to 4 for this design and zero or more issues.
- "top_problems" has at most 5 items: the problems you expect to hurt these users most in this task, ranked.
- "predicted_clicks" has exactly 5 points: where on Screen 2 (pixel coordinates of that image, x to the right, y down) participants are most likely to click, including clicks that would do nothing in a prototype.
- "predicted_outcomes" gives your best guess of the percentage of participants (0–100) reaching each step, if 40 people did this task unmoderated in this clickable prototype.
