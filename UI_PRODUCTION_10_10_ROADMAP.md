# Local AI Workstation UI Production Roadmap

Goal: turn the current Local AI Workstation UI from a clean MVP shell into a 10/10 production-grade offline AI image generation app for 2026 standards.

This document focuses only on UI, UX, interaction design, product polish, and creator workflow. It does not judge the backend inference quality.

## Current Score

Overall UI readiness: 3.5 / 10

Breakdown:

| Area | Current Score | Target |
| --- | ---: | ---: |
| Visual design quality | 5 / 10 | 10 / 10 |
| Generation workflow | 4 / 10 | 10 / 10 |
| Gallery workflow | 3 / 10 | 10 / 10 |
| Editing workflow | 1 / 10 | 10 / 10 |
| Job/progress UX | 4 / 10 | 10 / 10 |
| Error/loading/empty states | 2 / 10 | 10 / 10 |
| Responsive layout | 5 / 10 | 10 / 10 |
| Accessibility | 3 / 10 | 10 / 10 |
| Professional product feel | 4 / 10 | 10 / 10 |

## Product Positioning

The app should feel like a serious local creative workstation, not a generic admin dashboard.

Target feeling:

- Fast.
- Calm.
- Powerful.
- Offline-first.
- GPU-aware.
- Creator-centered.
- Professional enough to trust with real creative work.

Avoid:

- Empty admin panels.
- Placeholder tabs.
- Dead buttons.
- Generic dark dashboard styling.
- Hidden failures.
- Confusing job state.
- Making the user guess what happened.

## Target User

Primary user:

- Someone generating images locally on a consumer GPU.
- Wants control, privacy, repeatability, and speed.
- May be technical, but should not need to understand ComfyUI internals for basic work.

Important expectations:

- See generated images quickly.
- Reuse prompts and seeds.
- Understand GPU/VRAM status.
- Queue multiple jobs.
- Compare outputs.
- Save, download, delete, organize.
- Edit or upscale successful generations.
- Recover from failures without digging through logs.

## New App Structure

The current navigation is:

- Generate
- Edit
- Queue
- Gallery
- System

Recommended production navigation:

- Create
- Canvas
- Library
- Queue
- Models
- System

Reason:

- "Create" is more creator-friendly than "Generate".
- "Canvas" should be the real editing workspace.
- "Library" sounds more durable and professional than "Gallery".
- "Models" deserves its own section once multiple workflows/models exist.
- "System" remains for runtime/GPU diagnostics.

## Priority 1: Create Screen

The Create screen is the most important screen. It should become the core product experience.

### Current Problems

- Prompt box, aspect ratio, seed, and Generate button are too minimal.
- Preview is visually empty and not emotionally compelling.
- Advanced mode only exposes resolution and priority.
- No model selection.
- No workflow selection.
- No batch generation.
- No style presets.
- No prompt history.
- No output metadata.
- No clear generation settings summary.
- No disabled/loading state during submit.
- Empty prompt silently does nothing.

### Target Layout

Desktop layout:

- Left sidebar: compact app nav and GPU state.
- Main center: large image preview/result area.
- Right inspector: prompt and generation controls.
- Bottom strip: recent outputs or active batch thumbnails.

Recommended layout:

```text
+-------------------------------------------------------------+
| Nav | Create                         Queue/GPU status        |
|-----+-------------------------------------------------------|
|     | Result Preview / Compare View   Prompt + Settings      |
|     |                                                       |
|     |                                                       |
|     | Output actions                Batch thumbnails         |
+-------------------------------------------------------------+
```

### Create Screen Components

Add these controls:

- Positive prompt.
- Negative prompt.
- Model selector.
- Workflow selector.
- Aspect ratio selector.
- Width and height inputs.
- Batch count.
- Seed with random/fixed toggle.
- Steps.
- Guidance/CFG.
- Sampler or quality preset.
- Reference image upload with visible thumbnail.
- Mask/source image upload only when relevant.
- Style preset chips.
- Generate button with loading state.
- Cancel current job button.
- Generate variation button.
- Reuse last settings button.

### Prompt Area Requirements

The prompt field should feel like the main creative input.

Add:

- Larger prompt editor.
- Character/token estimate.
- Prompt enhancement action.
- Prompt history dropdown.
- Save prompt preset.
- Clear button.
- Negative prompt collapsible section.

Do not:

- Hide important prompt errors.
- Let empty prompt submit silently.
- Resize the layout unexpectedly when advanced controls appear.

### Generation Button States

The Generate button needs these states:

- Default: "Generate".
- Empty prompt: disabled or shows inline validation.
- Submitting: "Queuing...".
- Running: "Generating 42%".
- Cancel available while running.
- Failed: visible error with retry.
- Complete: "Generate again" or returns to default.

### Preview Area Requirements

The preview area should not feel like a blank box.

Add:

- High-quality empty state with subtle sample frame.
- Current job progress overlay.
- Result image.
- Zoom controls.
- Fit/fill toggle.
- Before/after comparison when editing.
- Fullscreen preview.
- Output metadata drawer.
- Action toolbar:
  - Save.
  - Download.
  - Copy prompt.
  - Reuse seed.
  - Variation.
  - Upscale.
  - Send to Canvas.
  - Delete.

### Acceptance Criteria

Create screen reaches 10/10 when:

- A first-time user knows exactly where to type and what will happen.
- A power user can control model, seed, size, batch, and quality.
- Running jobs show obvious progress and can be cancelled.
- Failures are visible, readable, and recoverable.
- Completed images can immediately be reused, edited, saved, downloaded, or compared.

## Priority 2: Canvas / Edit Screen

The current Edit screen is not production-ready because it shows buttons without real UI flows.

### Current Problems

- Tools are visible but not connected to an actual editing experience.
- No image loaded state.
- No brush.
- No mask.
- No tool settings.
- No layer/history controls.
- No before/after view.

### Target Canvas Experience

Canvas should be a real workspace for image-to-image workflows.

Core areas:

- Main canvas.
- Tool rail.
- Tool settings inspector.
- Layers/history panel.
- Prompt/settings panel for edit operation.

### Required Editing Tools

Only show tools that actually work. If a tool is not implemented, hide it or mark it as unavailable.

Production-ready tools:

- Inpaint.
- Outpaint.
- Erase.
- Upscale.
- Restore face.
- Replace background.
- Relight.
- Image-to-image strength.

### Canvas Controls

Add:

- Pan.
- Zoom.
- Fit to screen.
- Actual size.
- Brush size.
- Brush softness.
- Mask opacity.
- Undo.
- Redo.
- Clear mask.
- Invert mask.
- Before/after toggle.
- Accept result.
- Revert result.

### Canvas States

Required states:

- No image loaded.
- Image loaded.
- Mask drawing.
- Edit job queued.
- Edit job running.
- Edit complete.
- Edit failed.

### Acceptance Criteria

Canvas reaches 10/10 when:

- A user can send an image from Library/Create into Canvas.
- The loaded image is visible and editable.
- Every visible tool has a clear usable flow.
- Masking and edit progress feel reliable.
- Results can be accepted, reverted, or saved as new versions.

## Priority 3: Library

The current Gallery is too simple for production.

### Current Problems

- Cards only show image and prompt snippet.
- No image details.
- No open/lightbox view.
- No filtering.
- No sorting.
- No delete.
- No favorite.
- No reuse workflow.
- No generated metadata.

### Target Library Features

Add:

- Masonry or adaptive grid.
- Image detail modal.
- Prompt, negative prompt, seed, model, size, steps, created time.
- Favorite/star.
- Delete.
- Download.
- Copy image path.
- Copy prompt.
- Reuse settings.
- Generate variation.
- Send to Canvas.
- Filter by model.
- Filter by date.
- Filter favorites.
- Search prompt text.
- Sort newest/oldest/favorites.
- Multi-select.
- Batch delete/export.

### Image Card Requirements

Each card should show:

- Image thumbnail.
- Status if still generating.
- Favorite action.
- More menu.
- Short prompt.
- Model or workflow badge.
- Created time.

### Empty State

Current empty state is too plain.

Better empty state:

- Clear title.
- Short sentence.
- Primary action: Create image.
- Optional sample prompt suggestion.

### Acceptance Criteria

Library reaches 10/10 when:

- A user can manage hundreds of generated images.
- Every saved image can be inspected and reused.
- The user never loses track of prompt/seed/settings.
- Library actions are available without cluttering every card.

## Priority 4: Queue

The Queue screen should become a real job manager.

### Current Problems

- Job cards are basic.
- Prompt is truncated with no expansion.
- No duration estimate.
- No per-job controls except cancel.
- No retry.
- No priority editing.
- No logs/details drawer.
- No queue grouping.

### Target Queue Features

Add:

- Active job panel.
- Queued jobs list.
- Completed jobs list.
- Failed jobs list.
- Per-job progress.
- ETA or elapsed time.
- Cancel.
- Pause queue.
- Resume queue.
- Retry failed job.
- Duplicate job.
- Move job up/down.
- Change priority.
- Expand details.
- Error logs.

### Job Card Requirements

Each job card should show:

- Thumbnail if available.
- Prompt.
- Status.
- Progress.
- Model/workflow.
- Size.
- Seed.
- Created time.
- Runtime.
- Actions.

### Acceptance Criteria

Queue reaches 10/10 when:

- Users can understand what is running, what is next, and what failed.
- Failed jobs are recoverable.
- Queue control feels intentional, not passive.

## Priority 5: Models Screen

A serious 2026 AI image app needs a clear model/workflow management surface.

### Add Models Screen

Show:

- Installed models.
- Active/default model.
- Model type.
- Estimated VRAM requirement.
- Recommended resolution.
- Workflow compatibility.
- Last used.
- Favorite/default marker.
- Missing model warnings.

### Add Workflow Presets

Examples:

- Fast draft.
- Balanced.
- High detail.
- Portrait.
- Product shot.
- Anime.
- Photoreal.
- Inpaint.
- Upscale.

### Acceptance Criteria

Models reaches 10/10 when:

- The user knows which model is selected.
- The UI warns before selecting a model that is too heavy for the GPU.
- Workflows feel like product features, not raw backend files.

## Priority 6: System Screen

The System screen is useful but too raw.

### Current Problems

- Paths are shown as plain text.
- No health status summary.
- No troubleshooting actions.
- No provider status.
- No storage usage.
- No clear warning hierarchy.

### Target System Features

Add:

- Runtime health card.
- GPU card.
- VRAM card.
- Storage card.
- ComfyUI provider status.
- Model path status.
- Output path status.
- Database status.
- Open output folder action.
- Refresh diagnostics.
- Copy diagnostics.
- Clear cache action if implemented.
- Warning and error banners.

### Acceptance Criteria

System reaches 10/10 when:

- A user can tell whether the app is ready to generate.
- Problems are explained in plain language.
- Diagnostics can be copied for support/debugging.

## Visual Design Upgrade

The current UI is clean but too generic. It needs a more premium creative-app identity.

### Improve Visual Hierarchy

Use:

- Larger preview/result area.
- Smaller, denser settings panel.
- Clearer section grouping.
- Better button hierarchy.
- Less heavy shadow on every panel.
- More intentional contrast.

### Design System Tokens

Define tokens for:

- Background layers.
- Panel layers.
- Border colors.
- Text colors.
- Accent colors.
- Danger/warning/success.
- Focus ring.
- Spacing scale.
- Radius scale.
- Button sizes.
- Input sizes.

### Typography

Use:

- One strong system font stack or bundled local font.
- Clear type scale.
- Avoid oversized headings inside tool panels.
- Better label/value hierarchy.
- Consistent font weights.

### Buttons

Create button variants:

- Primary.
- Secondary.
- Ghost.
- Danger.
- Icon.
- Split button.
- Menu button.

Required button states:

- Default.
- Hover.
- Active.
- Focus-visible.
- Disabled.
- Loading.

### Icons

Add icons for:

- Generate.
- Create.
- Canvas.
- Library.
- Queue.
- Models.
- System.
- Download.
- Delete.
- Save.
- Copy.
- Refresh.
- Cancel.
- Retry.
- Favorite.
- Zoom in.
- Zoom out.
- Fit.
- Send to Canvas.

Icons make the UI feel more professional and reduce text-heavy buttons.

### Color Direction

Keep dark mode, but avoid one-note teal-on-black.

Recommended palette:

- Neutral dark base.
- Teal for primary create action.
- Amber for GPU/warning.
- Blue for info.
- Green for success.
- Red for destructive/error.
- Subtle purple only for creative/model accents.

Do not overuse gradients. Use them sparingly for brand or primary action polish.

## Responsive Design

The current mobile view technically works, but too much navigation appears before creation controls.

### Mobile Layout Target

Use:

- Top compact header.
- Bottom navigation or horizontal tab bar.
- Prompt first.
- Preview second.
- Settings in collapsible drawer.
- Queue status as compact sticky bar.

### Tablet Layout Target

Use:

- Left compact nav.
- Main preview.
- Bottom or right settings panel depending on width.

### Desktop Layout Target

Use:

- Persistent nav.
- Large preview center.
- Right settings inspector.
- Bottom thumbnails/queue.

### Responsive Acceptance Criteria

UI reaches 10/10 responsive quality when:

- No horizontal scrolling.
- No clipped button text.
- Prompt remains easy to edit.
- Preview remains visible without scrolling too far.
- Navigation does not dominate mobile.
- Touch targets are at least 44px.

## Accessibility Requirements

Add:

- `aria-current="page"` for active navigation.
- `aria-pressed` for mode buttons.
- `aria-live` region for job progress/status.
- Proper labels for icon buttons.
- Visible focus states.
- Keyboard navigation for tabs, dialogs, menus, and gallery cards.
- Escape to close modal.
- Enter/Space to activate focused controls.
- Reduced motion support.
- Sufficient contrast for muted labels.

Accessibility acceptance criteria:

- App can be used by keyboard.
- Screen reader users understand job status.
- Focus is visible everywhere.
- Dialog focus is trapped and restored.
- Color is never the only status signal.

## Empty, Loading, and Error States

Production apps feel solid because every state is designed.

### Required Empty States

- No generated images.
- No active jobs.
- No model selected.
- No GPU detected.
- No reference image.
- No image loaded in Canvas.

### Required Loading States

- Loading system status.
- Loading gallery.
- Loading queue.
- Submitting job.
- Running generation.
- Loading image preview.

### Required Error States

- Empty prompt.
- Generate request failed.
- Job failed.
- ComfyUI missing.
- Model missing.
- GPU unavailable.
- Image failed to load.
- Reference upload failed.
- Event stream disconnected.

Each error should include:

- What happened.
- Why it matters.
- What the user can do next.
- Retry action when possible.

## Interaction Polish

Add:

- Toast notifications.
- Confirmation dialog for delete.
- Keyboard shortcut hints in tooltips.
- Command menu for power users.
- Smooth but subtle transitions.
- Drag-and-drop visual feedback.
- Image skeleton loading.
- Menus instead of too many visible buttons.
- Inline validation.

Recommended shortcuts:

- Ctrl+Enter: generate.
- Esc: cancel modal/close preview.
- G: Create.
- L: Library.
- Q: Queue.
- C: Canvas.
- Ctrl+Z: undo in Canvas.
- Ctrl+Shift+Z: redo in Canvas.

## Data Display Standards

Every generated output should display or expose:

- Prompt.
- Negative prompt.
- Seed.
- Model.
- Workflow.
- Width.
- Height.
- Steps.
- Guidance.
- Sampler/preset.
- Created date/time.
- Duration.
- Output path.
- Job id.

Without this, the app is not production-grade for AI image work because repeatability is central.

## Files That Need UI Work

Current UI files:

- `local_ai_workstation/static/index.html`
- `local_ai_workstation/static/styles.css`
- `local_ai_workstation/static/app.js`

Recommended new structure:

```text
local_ai_workstation/static/
  index.html
  styles/
    tokens.css
    base.css
    layout.css
    components.css
    screens.css
  js/
    app.js
    api.js
    state.js
    views/
      create.js
      canvas.js
      library.js
      queue.js
      models.js
      system.js
    components/
      toast.js
      modal.js
      menu.js
      image-viewer.js
      job-card.js
```

The app can stay vanilla HTML/CSS/JS if desired, but the code should be split once the UI grows.

## Implementation Phases

### Phase 1: Production Shell

Score target: 5.5 / 10

Do:

- Rename Generate to Create.
- Add icons to navigation and major actions.
- Improve layout hierarchy.
- Add visible focus states.
- Add toast system.
- Add error banners.
- Add loading states.
- Add disabled Generate state for empty prompt.
- Add active job card.
- Add better empty preview state.

### Phase 2: Real Create Workflow

Score target: 7 / 10

Do:

- Add model/workflow selector.
- Add batch count.
- Add steps/guidance controls.
- Add seed random/fixed control.
- Add prompt history.
- Add reference image thumbnail preview.
- Add result action toolbar.
- Add output metadata drawer.
- Add cancel/retry.

### Phase 3: Library Upgrade

Score target: 8 / 10

Do:

- Add image detail modal.
- Add reuse prompt/settings.
- Add download/delete/favorite.
- Add search/filter/sort.
- Add metadata display.
- Add send to Canvas.

### Phase 4: Queue Manager

Score target: 8.5 / 10

Do:

- Add pause/resume queue.
- Add retry failed job.
- Add job detail drawer.
- Add active/queued/completed/failed grouping.
- Add ETA/elapsed time.
- Add better progress UI.

### Phase 5: Canvas MVP

Score target: 9 / 10

Do:

- Add real loaded image state.
- Add pan/zoom.
- Add mask brush UI.
- Add inpaint/upscale workflow controls.
- Add before/after.
- Add accept/revert result.

### Phase 6: Models and System Polish

Score target: 9.5 / 10

Do:

- Add Models screen.
- Add model health and VRAM hints.
- Add workflow presets.
- Improve System diagnostics.
- Add copy diagnostics.
- Add readiness summary.

### Phase 7: Final Production Polish

Score target: 10 / 10

Do:

- Full responsive QA.
- Keyboard navigation QA.
- Accessibility pass.
- Visual consistency pass.
- Empty/loading/error state pass.
- Long prompt stress test.
- Hundreds-of-images library test.
- Slow/failing backend test.
- 4 GB VRAM warning UX.

## 10/10 Definition

The UI is 10/10 when:

- It feels like a real creative workstation from the first screen.
- No visible button is fake.
- Every important action has feedback.
- Every failure is visible and recoverable.
- Generated images are easy to inspect, reuse, edit, and organize.
- The user always knows selected model, seed, settings, queue state, and GPU state.
- The UI works on desktop, tablet, and mobile without layout embarrassment.
- Keyboard and screen-reader support are respectable.
- The product feels calm, premium, and trustworthy.

## Final Recommendation

Do not try to make the current UI look prettier first. First make the workflow real.

Best order:

1. Create screen.
2. Library.
3. Queue.
4. Canvas.
5. Models.
6. System.
7. Visual polish and accessibility across everything.

The current app has a solid foundation, but the UI needs deeper product thinking. A production AI image app is not only a prompt box and a gallery. It is a repeatable creative loop: create, inspect, compare, reuse, edit, organize, and recover from failure.
